"""Tier 0 smoke tests on a handful of training patients (runbook C2, C6, D1, D2).

For each patient (T0 and T3 VOLSER series):
  C2  decode the UCSF analysis mask; compare segment volumes with published FTV
  D1  MAMA-MIA nnU-Net (patient's held-out fold) on the first post-contrast phase
      at T0 and T3; Dice vs expert mask at T0; predicted volume at T3
  D2  ANTs rigid -> affine -> SyN registration of T0 pre-contrast onto T3
      pre-contrast; warp the expert T0 mask; overlap with the T3 UCSF mask
  C6  PNG overlay per patient
Outputs: reports/archive/smoke/smoke_results.csv, reports/archive/smoke/*.png
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import traceback
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import SimpleITK as sitk

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from anchor.io.volser import read_mr_series, read_seg, resample_iso, resample_to, volume_ml  # noqa: E402

SCR = Path(os.environ.get("SMOKE_SCRATCH", f"/scratch/{os.environ['USER']}/anchor/smoke"))
OUT = ROOT / "reports" / "smoke"
SHARE = os.environ.get("MAMAMIA_DIR", str(ROOT / "data" / "mamamia_share"))
N = int(os.environ.get("SMOKE_N", "6"))


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


def fetch_from_login(remote, local):
    """/share1 is only mounted on the login node: copy over ssh."""
    if Path(remote).exists():  # staged copy in /home2
        return Path(remote)
    Path(local).parent.mkdir(parents=True, exist_ok=True)
    if not Path(local).exists():
        r = sh(f"scp -q -o BatchMode=yes ada:{remote} {local}")
        if r.returncode:
            raise RuntimeError(f"scp failed: {r.stderr[:200]}")
    return Path(local)


def nnunet_model_dir():
    d = SCR / "nnunet" / "full_image_dce_mri_tumor_segmentation"
    if not (d / "plans.json").exists():
        z = fetch_from_login(f"{SHARE}/nnunet_weights/full_image_dce_mri_tumor_segmentation.zip",
                             SCR / "nnunet" / "weights.zip")
        with zipfile.ZipFile(z) as zf:
            zf.extractall(SCR / "nnunet")
    return d


def dice(a, b):
    a, b = a.astype(bool), b.astype(bool)
    s = a.sum() + b.sum()
    return 2 * (a & b).sum() / s if s else np.nan


def main():
    import torch
    from idc_index import IDCClient
    from nnunetv2.inference.predict_from_raw_data import nnUNetPredictor
    import ants
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    OUT.mkdir(parents=True, exist_ok=True)
    split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    folds = pd.read_csv(ROOT / "data/mamamia/nnunet_heldout_fold.csv")
    mf = pd.read_excel(ROOT / "data/clinical/Multi-feature-MRI-NACT-Data.xlsx").set_index("CLINICAL-TRIAL-SUBJECT-ID")
    tr = split[(split.split == "train") & split.patient_id.isin(mf.index)]
    pts = tr.groupby("subtype").head(2).head(N)  # deterministic: first rows per subtype

    client = IDCClient()
    ids = ",".join(str(p) for p in pts.patient_id)
    sel = client.sql_query(f"""
      SELECT PatientID, StudyInstanceUID, SeriesInstanceUID, StudyDescription, SeriesDescription, Modality,
             CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) pid
      FROM index WHERE collection_id IN ('ispy2','acrin_6698') AND SeriesDescription LIKE '%VOLSER%'
        AND (StudyDescription LIKE '%T0' OR StudyDescription LIKE '%T3')
        AND CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) IN ({ids})""")
    sel = sel[sel.SeriesDescription.str.contains("original DCE|Analysis Mask|: PE2|: SER")]
    sel["tp"] = sel.StudyDescription.str[-2:]
    sel["kind"] = sel.SeriesDescription.str.extract(r"(original DCE|Analysis Mask|PE2|SER)$")[0]
    sel["uni"] = sel.SeriesDescription.str.contains("uni-lateral")
    sel = sel.sort_values("uni", ascending=False).drop_duplicates(["pid", "tp", "kind"])  # prefer uni-lateral
    dl = SCR / "dicom"
    t0 = time.time()
    client.download_from_selection(seriesInstanceUID=list(sel.SeriesInstanceUID), downloadDir=str(dl),
                                   dirTemplate="%SeriesInstanceUID", quiet=True, show_progress_bar=False)
    print(f"downloaded {len(sel)} series in {time.time()-t0:.0f}s", flush=True)

    mdir = nnunet_model_dir()
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    rows = []
    for _, p in pts.iterrows():
        pid = int(p.patient_id)
        r = {"pid": pid, "subtype": p.subtype, "pcr": int(p.pcr)}
        try:
            s = sel[sel.pid == pid].set_index(["tp", "kind"]).SeriesInstanceUID
            img = {tp: read_mr_series(dl / s[(tp, "original DCE")]) for tp in ("T0", "T3")}
            r["n_phases_T0"], r["n_phases_T3"] = len(img["T0"]), len(img["T3"])
            r["size_T0"], r["spacing_T0"] = img["T0"][0].GetSize(), tuple(round(x, 3) for x in img["T0"][0].GetSpacing())
            seg = {tp: read_seg(dl / s[(tp, "Analysis Mask")], img[tp][0]) for tp in ("T0", "T3")}
            r["seg_labels"] = json.dumps(list(seg["T0"].keys()))
            for tp in ("T0", "T3"):
                for lab, m in seg[tp].items():
                    r[f"vol_{tp}_{lab[:20]}"] = round(volume_ml(m), 3)
            r["pub_ftv_T0"], r["pub_ftv_T3"] = float(mf.loc[pid, "VOLUME_TUM_BLU_V10"]), float(mf.loc[pid, "VOLUME_TUM_BLU_V40"])
            # FTV from PE2 map inside the mask union (PE >= 70%)
            for tp in ("T0", "T3"):
                try:
                    pe = read_mr_series(dl / s[(tp, "PE2")])[0]
                    pe = resample_to(pe, img[tp][0])
                    union = np.zeros(sitk.GetArrayFromImage(img[tp][0]).shape, bool)
                    for m in seg[tp].values():
                        union |= sitk.GetArrayFromImage(m).astype(bool)
                    pa = sitk.GetArrayFromImage(pe)
                    sp = img[tp][0].GetSpacing()
                    r[f"pe2_range_{tp}"] = (float(np.percentile(pa, 1)), float(np.percentile(pa, 99)))
                    r[f"ftv_pe70_in_union_{tp}"] = float((union & (pa >= 70)).sum() * np.prod(sp) / 1000)
                except Exception as e:
                    r[f"pe_err_{tp}"] = f"{type(e).__name__}: {e}"[:120]

            # expert T0 mask (MAMA-MIA, full-image space) -> crop grid
            exp = sitk.ReadImage(str(fetch_from_login(f"{SHARE}/segmentations_expert/ISPY2_{pid}.nii.gz",
                                                      SCR / "expert" / f"ISPY2_{pid}.nii.gz")))
            exp_t0 = resample_to(sitk.Cast(exp, sitk.sitkUInt8), img["T0"][0], nearest=True)
            r["expert_vol_T0_in_crop"] = round(volume_ml(exp_t0), 3)

            # D1: nnU-Net on first post-contrast phase, z-scored over all phases, 1 mm iso
            k = folds.set_index("patient_id").heldout_fold.get(f"ISPY2_{pid}", 0)
            r["nnunet_fold"] = int(k)
            pred = nnUNetPredictor(tile_step_size=0.5, use_gaussian=True, use_mirroring=False, device=dev,
                                   verbose=False, allow_tqdm=False)
            pred.initialize_from_trained_model_folder(str(mdir), use_folds=(int(k),), checkpoint_name="checkpoint_final.pth")
            preds = {}
            for tp in ("T0", "T3"):
                allp = np.stack([sitk.GetArrayFromImage(x) for x in img[tp]])
                mu, sd = allp.mean(), allp.std() + 1e-6
                ph = img[tp][1] if len(img[tp]) > 1 else img[tp][0]
                z = sitk.GetImageFromArray((sitk.GetArrayFromImage(ph) - mu) / sd); z.CopyInformation(ph)
                zi = resample_iso(z, 1.0)
                d = SCR / "nnunet_io" / f"{pid}_{tp}"; d.mkdir(parents=True, exist_ok=True)
                sitk.WriteImage(zi, str(d / "case_0000.nii.gz"))
                t1 = time.time()
                pred.predict_from_files([[str(d / "case_0000.nii.gz")]], [str(d / "pred")], save_probabilities=False,
                                        overwrite=True, num_processes_preprocessing=2, num_processes_segmentation_export=1)
                r[f"nnunet_sec_{tp}"] = round(time.time() - t1, 1)
                pm = resample_to(sitk.Cast(sitk.ReadImage(str(d / "pred.nii.gz")), sitk.sitkUInt8), img[tp][0], nearest=True)
                preds[tp] = pm
                r[f"nnunet_vol_{tp}"] = round(volume_ml(pm), 3)
            r["dice_nnunet_vs_expert_T0"] = round(dice(sitk.GetArrayFromImage(preds["T0"]), sitk.GetArrayFromImage(exp_t0)), 3)

            # D2: register T0 pre-contrast -> T3 pre-contrast, warp expert mask
            fix = ants.from_numpy(sitk.GetArrayFromImage(img["T3"][0]).transpose(2, 1, 0),
                                  origin=img["T3"][0].GetOrigin(), spacing=img["T3"][0].GetSpacing(),
                                  direction=np.array(img["T3"][0].GetDirection()).reshape(3, 3))
            mov = ants.from_numpy(sitk.GetArrayFromImage(img["T0"][0]).transpose(2, 1, 0),
                                  origin=img["T0"][0].GetOrigin(), spacing=img["T0"][0].GetSpacing(),
                                  direction=np.array(img["T0"][0].GetDirection()).reshape(3, 3))
            msk = ants.from_numpy(sitk.GetArrayFromImage(exp_t0).transpose(2, 1, 0).astype(np.float32),
                                  origin=img["T0"][0].GetOrigin(), spacing=img["T0"][0].GetSpacing(),
                                  direction=np.array(img["T0"][0].GetDirection()).reshape(3, 3))
            t1 = time.time()
            reg = ants.registration(fixed=fix, moving=mov, type_of_transform="SyN")
            r["reg_sec"] = round(time.time() - t1, 1)
            warped = ants.apply_transforms(fixed=fix, moving=msk, transformlist=reg["fwdtransforms"],
                                           interpolator="nearestNeighbor").numpy().transpose(2, 1, 0) > 0.5
            ident = sitk.GetArrayFromImage(resample_to(exp_t0, img["T3"][0], nearest=True)).astype(bool)
            t3_union = np.zeros_like(warped)
            for m in seg["T3"].values():
                t3_union |= sitk.GetArrayFromImage(m).astype(bool)
            vox = np.prod(img["T3"][0].GetSpacing()) / 1000
            r["bed_vol_identity_ml"], r["bed_vol_syn_ml"] = round(ident.sum() * vox, 3), round(warped.sum() * vox, 3)
            r["t3_mask_union_ml"] = round(t3_union.sum() * vox, 3)
            r["frac_t3mask_inside_bed_syn"] = round((t3_union & warped).sum() / t3_union.sum(), 3) if t3_union.sum() else np.nan
            r["frac_t3mask_inside_bed_identity"] = round((t3_union & ident).sum() / t3_union.sum(), 3) if t3_union.sum() else np.nan

            # C6: overlay at the expert mask's largest slice (T0) and the bed's largest slice (T3)
            ph0 = sitk.GetArrayFromImage(img["T0"][1 if len(img["T0"]) > 1 else 0])
            ph3 = sitk.GetArrayFromImage(img["T3"][1 if len(img["T3"]) > 1 else 0])
            e0 = sitk.GetArrayFromImage(exp_t0)
            z0 = int(np.argmax(e0.sum((1, 2)))) if e0.any() else ph0.shape[0] // 2
            z3 = int(np.argmax(warped.sum((1, 2)))) if warped.any() else ph3.shape[0] // 2
            fig, ax = plt.subplots(1, 2, figsize=(10, 5))
            ax[0].imshow(ph0[z0], cmap="gray"); ax[0].contour(e0[z0], [0.5], colors="lime")
            ax[0].contour(sitk.GetArrayFromImage(preds["T0"])[z0], [0.5], colors="red")
            ax[0].set_title(f"T0 {pid}: expert (green), nnU-Net (red)")
            ax[1].imshow(ph3[z3], cmap="gray"); ax[1].contour(warped[z3], [0.5], colors="yellow")
            ax[1].contour(t3_union[z3], [0.5], colors="cyan"); ax[1].contour(sitk.GetArrayFromImage(preds["T3"])[z3], [0.5], colors="red")
            ax[1].set_title(f"T3 pCR={int(p.pcr)}: bed (yellow), UCSF (cyan), nnU-Net (red)")
            for a in ax:
                a.axis("off")
            fig.tight_layout(); fig.savefig(OUT / f"qc_{pid}.png", dpi=110); plt.close(fig)
        except Exception as e:
            r["error"] = f"{type(e).__name__}: {e}"[:300]
            traceback.print_exc()
        rows.append(r)
        print(json.dumps(r, default=str), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "smoke_results.csv", index=False)


if __name__ == "__main__":
    main()
