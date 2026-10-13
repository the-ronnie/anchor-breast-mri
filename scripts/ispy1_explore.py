"""Tier 4 prep: inspect I-SPY 1 series structure for a few patients (no labels touched).

Usage (compute node): python scripts/ispy1_explore.py ISPY1_1001 ISPY1_1002
"""
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pydicom
import SimpleITK as sitk
from idc_index import IDCClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.io.volser import read_mr_series, read_seg  # noqa: E402

SCR = Path(f"/scratch/{os.environ['USER']}/anchor/ispy1_explore")
c = IDCClient()
for pid in sys.argv[1:]:
    d = c.index[(c.index.collection_id == "ispy1") & (c.index.PatientID == pid)].copy()
    d = d[d.Modality.isin(["MR", "SEG"])]
    studies = d.groupby("StudyInstanceUID").StudyDate.first().sort_values()
    print(f"\n######## {pid}: {len(studies)} studies", flush=True)
    for v, (st, date) in enumerate(studies.items(), 1):
        if v not in (1, 4):
            continue
        s = d[d.StudyInstanceUID == st]
        print(f"--- visit {v} date {date} :: {s.StudyDescription.iloc[0]}")
        keep = s[s.SeriesDescription.str.contains("PE|SER|SEG|Segm|dyn|Dyn|SPGR|fl3d|FL3D|3dfgre|VIBRANT|SAG|sag", regex=True)]
        dst = SCR / pid / f"v{v}"
        c.download_from_selection(seriesInstanceUID=list(keep.SeriesInstanceUID), downloadDir=str(dst),
                                  dirTemplate="%SeriesInstanceUID", quiet=True, show_progress_bar=False,
                                  source_bucket_location="gcs")
        for _, r in keep.sort_values("SeriesNumber").iterrows():
            f = sorted((dst / r.SeriesInstanceUID).glob("*"))
            ds = pydicom.dcmread(str(f[0]), stop_before_pixels=True)
            line = f"  [{r.Modality}] #{r.SeriesNumber} '{r.SeriesDescription}' n={len(f)}"
            if r.Modality == "MR":
                try:
                    ph = read_mr_series(dst / r.SeriesInstanceUID)
                    a = sitk.GetArrayFromImage(ph[0])
                    line += f" phases={len(ph)} size={ph[0].GetSize()} sp={tuple(round(x, 2) for x in ph[0].GetSpacing())} " \
                            f"range=({a.min():.0f},{a.max():.0f}) dir={tuple(round(x, 1) for x in ph[0].GetDirection()[:3])}"
                except Exception as e:
                    line += f" READ-ERR {e}"
            else:
                segs = [(int(q.SegmentNumber), str(q.SegmentLabel)) for q in ds.SegmentSequence]
                line += f" type={getattr(ds, 'SegmentationType', '?')} segs={segs} frames={getattr(ds, 'NumberOfFrames', '?')}"
                line += f" refSeries={[x.SeriesInstanceUID[-12:] for x in getattr(ds, 'ReferencedSeriesSequence', [])]}"
            print(line + f" uid=..{r.SeriesInstanceUID[-12:]}", flush=True)
    num = pid.split("_")[-1]
    ep = ROOT / "data/mamamia_share/segmentations_expert" / f"ISPY1_{num}.nii.gz"
    if ep.exists():
        e = sitk.ReadImage(str(ep))
        a = sitk.GetArrayFromImage(e)
        print(f"  MAMA-MIA expert: size={e.GetSize()} sp={tuple(round(x, 2) for x in e.GetSpacing())} "
              f"dir={tuple(round(x, 1) for x in e.GetDirection())} vox={int(a.sum())} values={sorted(np.unique(a))[:5]}")
    else:
        print("  MAMA-MIA expert: missing")
