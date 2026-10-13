"""Tier 4 prep: validate the I-SPY 1 loader on a few patients (no outcome labels touched).

Prints, per patient: phases, FTV / VOI volumes at MRI1 and MRI4, and Dice of the MAMA-MIA
expert mask vs the UCSF FTV at MRI1 for all 8 index-space flips. Also cohort eligibility counts.
Usage: python scripts/ispy1_check.py N   (N patients with expert masks)
"""
import itertools
import os
import sys
from pathlib import Path

import numpy as np
import SimpleITK as sitk
from idc_index import IDCClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.io import ispy1  # noqa: E402
from anchor.io.volser import volume_ml  # noqa: E402

EXP = ROOT / "data/mamamia_share/segmentations_expert"
SCR = Path(f"/scratch/{os.environ['USER']}/anchor/ispy1_check")
c = IDCClient()
tab = ispy1.series_table(c)
tab.to_csv(ROOT / "data/derived/ispy1_series_table.csv", index=False)
have = tab.pivot_table(index=["pid", "visit"], columns="kind", values="SeriesInstanceUID", aggfunc="first")
ok = have.dropna(subset=["dce", "ftv_voi"]).reset_index()
both = ok.groupby("pid").visit.apply(lambda v: {1, 4} <= set(v))
pids_all = sorted(tab.pid.unique())
print(f"patients {len(pids_all)}; with MRI1+MRI4 (DCE + VOI FTV) {int(both.sum())}; "
      f"+ expert mask {sum(both[p] and (EXP / f'ISPY1_{p.split('_')[1]}.nii.gz').exists() for p in both.index)}", flush=True)
print(have.notna().groupby(level=1).sum().to_string(), flush=True)

n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
cand = [p for p in both.index if both[p] and (EXP / f"ISPY1_{p.split('_')[1]}.nii.gz").exists()][:n]
best = {}
for pid in cand:
    out = {}
    for v in (1, 4):
        s = tab[(tab.pid == pid) & (tab.visit == v)].set_index("kind")
        dl = SCR / pid / f"v{v}"
        c.download_from_selection(seriesInstanceUID=list(s.SeriesInstanceUID), downloadDir=str(dl),
                                  dirTemplate="%SeriesInstanceUID", quiet=True, show_progress_bar=False,
                                  source_bucket_location="gcs")
        d = ispy1.load_visit(dl, s)
        out[v] = d
        print(f"{pid} MRI{v}: phases={len(d['dce'])} size={d['ref'].GetSize()} FTV={volume_ml(d['ftv']):.2f} mL "
              f"VOI={volume_ml(d['voi']):.1f} mL breast_frac={d['bg'].mean():.2f}", flush=True)
    e = sitk.GetArrayFromImage(sitk.ReadImage(str(EXP / f"ISPY1_{pid.split('_')[1]}.nii.gz"))) > 0
    f = sitk.GetArrayFromImage(out[1]["ftv"]).astype(bool)
    res = {}
    for fl in itertools.product((0, 1), repeat=3):
        sl = tuple(slice(None, None, -1) if x else slice(None) for x in fl)
        a = e[sl]
        res[fl] = 2 * (a & f).sum() / max(a.sum() + f.sum(), 1)
    top = sorted(res.items(), key=lambda kv: -kv[1])[:3]
    print(f"   expert Dice vs FTV by (z,y,x) flip: " + ", ".join(f"{k}:{v:.2f}" for k, v in top), flush=True)
    best[pid] = top[0][0]
print("best flips:", best)
