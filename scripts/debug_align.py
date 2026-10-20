"""Find the orientation convention of MAMA-MIA expert masks relative to the
I-SPY 2 DICOM geometry, and verify FTV decoding (C2). Runs on the node that
holds the smoke-test scratch data."""
import itertools
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import SimpleITK as sitk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.io.volser import decode_analysis_mask, read_mr_series, read_seg, resample_to, volume_ml  # noqa: E402
from idc_index import IDCClient  # noqa: E402

SCR = Path(f"/scratch/{os.environ['USER']}/anchor/smoke")
mf = pd.read_excel(ROOT / "data/clinical/Multi-feature-MRI-NACT-Data.xlsx").set_index("CLINICAL-TRIAL-SUBJECT-ID")
res = pd.read_csv(ROOT / "reports/archive/smoke/smoke_results.csv")
c = IDCClient()


def dice(a, b):
    a, b = a.astype(bool), b.astype(bool)
    return 2 * (a & b).sum() / max(a.sum() + b.sum(), 1)


def lps_swap(im):
    D = np.array(im.GetDirection()).reshape(3, 3); o = np.array(im.GetOrigin())
    S = np.diag([-1, -1, 1])
    out = sitk.Image(im); out.SetDirection(tuple((S @ D).ravel())); out.SetOrigin(tuple(S @ o)); return out


for pid in res.pid:
    sel = c.sql_query(f"""SELECT SeriesInstanceUID, StudyDescription, SeriesDescription FROM index
        WHERE collection_id IN ('ispy2','acrin_6698') AND PatientID LIKE '%{pid}' AND StudyDescription LIKE '%T0'
        AND SeriesDescription LIKE '%VOLSER%' """)
    sel["kind"] = sel.SeriesDescription.str.extract(r"(original DCE|Analysis Mask)$")[0]
    sel = sel.dropna(subset=["kind"]).sort_values("SeriesDescription", ascending=False).drop_duplicates("kind").set_index("kind")
    dce = read_mr_series(SCR / "dicom" / sel.loc["original DCE", "SeriesInstanceUID"])
    ref = dce[0]
    am = list(read_seg(SCR / "dicom" / sel.loc["Analysis Mask", "SeriesInstanceUID"], ref).values())[0]
    dec = decode_analysis_mask(am)
    ftv, voi = sitk.GetArrayFromImage(dec["ftv"]), sitk.GetArrayFromImage(dec["voi"])
    vals, cnts = np.unique(sitk.GetArrayFromImage(am), return_counts=True)
    print(f"\n### {pid}  pub FTV T0 = {mf.loc[pid,'VOLUME_TUM_BLU_V10']:.2f} cc | decoded FTV = {volume_ml(dec['ftv']):.2f} | VOI = {volume_ml(dec['voi']):.2f} mL")
    print("   mask values (top):", dict(sorted(zip(vals.tolist(), cnts.tolist()), key=lambda x: -x[1])[:8]))
    pred = sitk.ReadImage(str(SCR / "nnunet_io" / f"{pid}_T0" / "pred.nii.gz"))
    P = sitk.GetArrayFromImage(resample_to(sitk.Cast(pred, sitk.sitkUInt8), ref, nearest=True))
    print(f"   Dice nnU-Net vs UCSF FTV: {dice(P, ftv):.3f} | nnU-Net inside VOI: {(P.astype(bool) & voi.astype(bool)).sum()/max(P.sum(),1):.2f}")
    exp = sitk.Cast(sitk.ReadImage(str(ROOT / f"data/mamamia_share/segmentations_expert/ISPY2_{pid}.nii.gz")), sitk.sitkUInt8)
    print("   expert header: size", exp.GetSize(), "spacing", tuple(round(x, 3) for x in exp.GetSpacing()),
          "dir", tuple(round(x, 2) for x in exp.GetDirection()), "| ours dir", tuple(round(x, 2) for x in ref.GetDirection()))
    best = []
    for swap in (False, True):
        base = lps_swap(exp) if swap else exp
        for flips in itertools.product([False, True], repeat=3):
            cand = sitk.Flip(base, list(flips)) if any(flips) else base
            E = sitk.GetArrayFromImage(resample_to(cand, ref, nearest=True))
            best.append((dice(E, ftv), dice(E, P), int(E.sum() > 0), swap, flips))
    best.sort(key=lambda x: -x[0])
    for b in best[:4]:
        print(f"   lps_swap={b[3]!s:5} flips={b[4]}  Dice vs FTV {b[0]:.3f}  vs nnU-Net {b[1]:.3f}")


print("\n===== index-space test (expert array vs our arrays, same grid size) =====")
for pid in res.pid:
    sel = c.sql_query(f"""SELECT SeriesInstanceUID, SeriesDescription FROM index
        WHERE collection_id IN ('ispy2','acrin_6698') AND PatientID LIKE '%{pid}' AND StudyDescription LIKE '%T0'
        AND SeriesDescription LIKE '%VOLSER%' """)
    sel["kind"] = sel.SeriesDescription.str.extract(r"(original DCE|Analysis Mask)$")[0]
    sel = sel.dropna(subset=["kind"]).sort_values("SeriesDescription", ascending=False).drop_duplicates("kind").set_index("kind")
    ref = read_mr_series(SCR / "dicom" / sel.loc["original DCE", "SeriesInstanceUID"])[0]
    ftv = sitk.GetArrayFromImage(decode_analysis_mask(list(read_seg(SCR / "dicom" / sel.loc["Analysis Mask", "SeriesInstanceUID"], ref).values())[0])["ftv"])
    E0 = sitk.GetArrayFromImage(sitk.ReadImage(str(ROOT / f"data/mamamia_share/segmentations_expert/ISPY2_{pid}.nii.gz"))).astype(bool)
    out = []
    for fz, fy, fx in itertools.product([False, True], repeat=3):
        E = E0[::-1 if fz else 1, ::-1 if fy else 1, ::-1 if fx else 1]
        if E.shape == ftv.shape:
            out.append((dice(E, ftv), (fz, fy, fx)))
    out.sort(key=lambda x: -x[0])
    print(pid, "shape match:", E0.shape == ftv.shape, "| best flips (z,y,x):", out[:2])
