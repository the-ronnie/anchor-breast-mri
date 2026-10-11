"""Tier 0 pilot (runbook B2, C1-C3): download T0 + T3 VOLSER series for 20
training-split patients, time it, and inspect the DICOM so the full pipeline
can be designed against real data.

Writes reports/pilot/pilot_summary.json and reports/pilot/series_inspection.csv.
Every check is wrapped so one bad series never stops the run.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
import pydicom

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = Path(os.environ.get("PILOT_SCRATCH", f"/scratch/{os.environ['USER']}/anchor/pilot"))
OUT = ROOT / "reports" / "pilot"
WANT = ("original DCE", "PE2", ": SER", "Analysis Mask")


def pick_patients(n_per_subtype: int = 5, seed: int = 0) -> pd.DataFrame:
    s = pd.read_csv(ROOT / "splits" / "ispy2_split_v1.csv")
    s = s[s.split == "train"]
    mf_path = ROOT / "data" / "clinical" / "Multi-feature-MRI-NACT-Data.xlsx"
    if mf_path.exists():  # prefer patients with published FTV so C2 can be cross-checked
        mf = pd.read_excel(mf_path)
        s["has_mf"] = s.patient_id.isin(mf["CLINICAL-TRIAL-SUBJECT-ID"])
        s = s.sort_values("has_mf", ascending=False)
    rng = np.random.default_rng(seed)
    picks = []
    for _, g in s.groupby("subtype"):
        g = g[g.get("has_mf", True)] if "has_mf" in g and g.has_mf.sum() >= n_per_subtype else g
        picks.append(g.iloc[rng.permutation(len(g))[:n_per_subtype]])
    return pd.concat(picks)


def select_series(client, pids) -> pd.DataFrame:
    ids = ",".join(str(int(p)) for p in pids)
    q = f"""
    SELECT collection_id, PatientID, StudyInstanceUID, SeriesInstanceUID, StudyDescription,
           SeriesDescription, Modality, series_size_MB, instanceCount,
           CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) pid
    FROM index
    WHERE collection_id IN ('ispy2','acrin_6698')
      AND (StudyDescription LIKE '%T0' OR StudyDescription LIKE '%T3')
      AND SeriesDescription LIKE '%VOLSER%'
      AND CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) IN ({ids})"""
    d = client.sql_query(q)
    d = d[d.SeriesDescription.apply(lambda x: any(w in x for w in WANT))]
    d["tp"] = d.StudyDescription.str[-2:]
    d["variant"] = np.where(d.SeriesDescription.str.contains("uni-lateral"), "uni", "bi")
    return d


def inspect_mr(folder: Path) -> dict:
    files = sorted(folder.rglob("*.dcm")) or sorted(p for p in folder.rglob("*") if p.is_file())
    ds = [pydicom.dcmread(str(f), stop_before_pixels=True) for f in files]
    first = pydicom.dcmread(str(files[0]))
    arr = first.pixel_array.astype(float)
    tps = {getattr(d, "TemporalPositionIdentifier", None) for d in ds}
    locs = {round(float(d.ImagePositionPatient[2]), 2) for d in ds if hasattr(d, "ImagePositionPatient")}
    return {"n_files": len(files), "rows": first.Rows, "cols": first.Columns,
            "pixel_spacing": [float(x) for x in first.PixelSpacing],
            "slice_thickness": float(getattr(first, "SliceThickness", np.nan)),
            "n_slice_positions": len(locs), "n_temporal_positions": len([t for t in tps if t is not None]),
            "orientation": [round(float(x), 2) for x in first.ImageOrientationPatient],
            "manufacturer": str(getattr(first, "Manufacturer", "")),
            "first_slice_min_max": [float(arr.min()), float(arr.max())]}


def inspect_seg(folder: Path) -> dict:
    f = next(p for p in folder.rglob("*") if p.is_file())
    ds = pydicom.dcmread(str(f))
    segs = [{"num": int(s.SegmentNumber), "label": str(s.SegmentLabel),
             "description": str(getattr(s, "SegmentDescription", ""))} for s in ds.SegmentSequence]
    px = ds.pixel_array  # frames x rows x cols
    px = px[None] if px.ndim == 2 else px
    sh = ds.SharedFunctionalGroupsSequence[0]
    pm = sh.PixelMeasuresSequence[0]
    spacing = [float(x) for x in pm.PixelSpacing]
    thick = float(getattr(pm, "SpacingBetweenSlices", getattr(pm, "SliceThickness", np.nan)))
    vox_ml = spacing[0] * spacing[1] * thick / 1000.0
    per_frame_seg = [int(fg.SegmentIdentificationSequence[0].ReferencedSegmentNumber)
                     for fg in ds.PerFrameFunctionalGroupsSequence]
    vols = {}
    for s in segs:
        idx = [i for i, n in enumerate(per_frame_seg) if n == s["num"]]
        vols[s["label"]] = round(float(px[idx].astype(bool).sum() * vox_ml), 3)
    return {"segmentation_type": str(ds.SegmentationType), "n_frames": int(ds.NumberOfFrames),
            "segments": segs, "segment_volumes_ml": vols, "voxel_ml": vox_ml,
            "pixel_spacing": spacing, "slice_spacing": thick}


def main():
    from idc_index import IDCClient
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {"node": os.uname().nodename}
    pts = pick_patients()
    summary["patients"] = pts[["patient_id", "subtype", "collection_id"]].to_dict("records")
    client = IDCClient()
    sel = select_series(client, pts.patient_id)
    summary["series_selected"] = int(len(sel))
    summary["selected_GB"] = round(sel.series_size_MB.sum() / 1024, 2)
    summary["variants"] = sel.groupby(["tp", "variant"]).size().reset_index().values.tolist()

    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    t0 = time.time()
    client.download_from_selection(seriesInstanceUID=list(sel.SeriesInstanceUID), downloadDir=str(SCRATCH),
                                   dirTemplate="%PatientID/%StudyInstanceUID/%SeriesInstanceUID", quiet=True,
                                   show_progress_bar=False)
    dt = time.time() - t0
    got = sum(f.stat().st_size for f in SCRATCH.rglob("*") if f.is_file()) / 2**30
    summary["download_seconds"] = round(dt, 1)
    summary["download_GB"] = round(got, 2)
    summary["throughput_MBps"] = round(got * 1024 / max(dt, 1), 1)
    n_pat = 865
    summary["extrapolated_full_T0T3_hours"] = round(dt / len(pts) * n_pat / 3600, 2)
    summary["extrapolated_full_T0T3_GB"] = round(got / len(pts) * n_pat, 1)

    rows = []
    for _, r in sel.iterrows():
        folder = SCRATCH / r.PatientID / r.StudyInstanceUID / r.SeriesInstanceUID
        row = {"pid": r.pid, "tp": r.tp, "variant": r.variant, "series": r.SeriesDescription.split(": ")[-1]}
        try:
            info = inspect_seg(folder) if r.Modality == "SEG" else inspect_mr(folder)
            row.update({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in info.items()})
        except Exception as e:  # keep going
            row["error"] = f"{type(e).__name__}: {e}"
        rows.append(row)
    insp = pd.DataFrame(rows)
    insp.to_csv(OUT / "series_inspection.csv", index=False)

    # C1: dcm2niix on one original-DCE series per visit for 3 patients
    conv = []
    for _, r in sel[sel.SeriesDescription.str.endswith("original DCE")].head(6).iterrows():
        folder = SCRATCH / r.PatientID / r.StudyInstanceUID / r.SeriesInstanceUID
        od = SCRATCH / "nifti" / f"{r.pid}_{r.tp}"
        od.mkdir(parents=True, exist_ok=True)
        p = subprocess.run(["dcm2niix", "-z", "y", "-f", "dce", "-o", str(od), str(folder)],
                           capture_output=True, text=True)
        outs = [x.name for x in od.glob("*.nii.gz")]
        shapes = []
        try:
            import nibabel as nib
            shapes = [list(nib.load(str(od / o)).shape) for o in outs]
        except Exception as e:
            shapes = [f"nibabel: {e}"]
        conv.append({"pid": int(r.pid), "tp": r.tp, "rc": p.returncode, "outputs": outs, "shapes": shapes,
                     "warnings": [l for l in p.stdout.splitlines() if "Warning" in l][:5]})
    summary["dcm2niix"] = conv

    # C2: compare SEG segment volumes with published FTV (VOLUME_TUM_BLU_V10 = T0, V40 = T3)
    mf_path = ROOT / "data" / "clinical" / "Multi-feature-MRI-NACT-Data.xlsx"
    if mf_path.exists() and "segment_volumes_ml" in insp:
        mf = pd.read_excel(mf_path).set_index("CLINICAL-TRIAL-SUBJECT-ID")
        cmp_rows = []
        for _, r in insp[insp.series == "Analysis Mask"].iterrows():
            if r.pid in mf.index and isinstance(r.get("segment_volumes_ml"), str):
                pub = mf.loc[r.pid, "VOLUME_TUM_BLU_V10" if r.tp == "T0" else "VOLUME_TUM_BLU_V40"]
                cmp_rows.append({"pid": int(r.pid), "tp": r.tp, "published_ftv_cc": float(pub),
                                 "segment_volumes_ml": json.loads(r.segment_volumes_ml)})
        summary["ftv_crosscheck"] = cmp_rows
    labels = insp.get("segments")
    summary["seg_segment_labels"] = sorted(set(labels.dropna())) if labels is not None else []
    summary["errors"] = insp["error"].dropna().tolist()[:20] if "error" in insp else []
    (OUT / "pilot_summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("patients",)}, indent=1, default=str)[:6000])


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
