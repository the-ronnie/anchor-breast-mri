"""H4: can a segmenter trained on post-treatment scans fix the segmentation shift (B3)?

nnU-Net v2 (3d_fullres, 250 epochs, fold "all") is trained on the I-SPY 2 *train* T3 scans with the trial's T3 FTV mask
as label, using the same input as the MAMA-MIA segmenter (first post-contrast phase, z-scored over all phases, 1 mm
iso). It then predicts the I-SPY 2 *cal* T3 scans. Compared with the pre-treatment MAMA-MIA nnU-Net (nn_T3_* features)
and the tumour-bed features on the same cal patients: "tumour" found in pCR patients, Dice vs FTV, and the predicted
volume as a rule-out score (AUROC; CRC alpha = 0.10 cal halves). No test data.
Stages (run on one GPU node, everything on node-local /scratch; only small outputs go home):
  python scripts/h4_t3_segmenter.py export      # download T3, write nnU-Net raw dataset 501
  (nnUNetv2_plan_and_preprocess / nnUNetv2_train / nnUNetv2_predict: see scripts/ada/ada_h4.sbatch)
  python scripts/h4_t3_segmenter.py evaluate    # cal predictions -> preds/h4_t3seg_cal.csv
"""
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import SimpleITK as sitk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.pipeline import arr, like, load_tp_ispy2, resample_to, series_table  # noqa: E402

RAW = Path(os.environ["nnUNet_raw"]) / "Dataset501_ISPY2T3"
DL = Path(os.environ.get("ANCHOR_SCRATCH", "/scratch")) / "h4_dl"


def iso_input(dce):
    allp = np.stack([arr(x) for x in dce])
    mu, sd = float(allp.mean()), float(allp.std()) + 1e-6
    ph = dce[1] if len(dce) > 1 else dce[0]
    z = like((arr(ph) - mu) / sd, ph, np.float32)
    sp, sz = np.array(z.GetSpacing()), np.array(z.GetSize())
    return sitk.Resample(z, [int(round(s)) for s in sz * sp], sitk.Transform(), sitk.sitkLinear, z.GetOrigin(),
                         (1.0, 1.0, 1.0), z.GetDirection(), 0.0, sitk.sitkFloat32)


def export():
    from idc_index import IDCClient
    client = IDCClient()
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    sp = sp[sp.split.isin(["train", "cal"])]
    for sub in ("imagesTr", "labelsTr", "imagesTs", "labelsTs"):
        (RAW / sub).mkdir(parents=True, exist_ok=True)
    pids = sp.patient_id.tolist()
    sel = series_table(client, pids)
    sel = sel[(sel.tp == "T3") & sel.kind.isin(["original DCE", "Analysis Mask"])]
    n_tr = 0
    for i in range(0, len(pids), 8):
        chunk = pids[i:i + 8]
        shutil.rmtree(DL, ignore_errors=True); DL.mkdir(parents=True)
        client.download_from_selection(seriesInstanceUID=list(sel[sel.pid.isin(chunk)].SeriesInstanceUID), downloadDir=str(DL),
                                       dirTemplate="%SeriesInstanceUID", quiet=True, show_progress_bar=False,
                                       source_bucket_location=os.environ.get("ANCHOR_IDC_BUCKET", "gcs"))
        for pid in chunk:
            try:
                s = sel[sel.pid == pid].set_index(["tp", "kind"])
                L = load_tp_ispy2(DL, s, "T3")
                img = iso_input(L["dce"])
                lab = resample_to(sitk.Cast(L["ftv"], sitk.sitkUInt8), img, nearest=True)
                split = sp.loc[sp.patient_id == pid, "split"].iloc[0]
                d = "Tr" if split == "train" else "Ts"
                sitk.WriteImage(img, str(RAW / f"images{d}" / f"ISPY2_{pid}_0000.nii.gz"))
                sitk.WriteImage(lab, str(RAW / f"labels{d}" / f"ISPY2_{pid}.nii.gz"))
                n_tr += d == "Tr"
            except Exception as e:  # keep going
                print("ERR", pid, type(e).__name__, str(e)[:120], flush=True)
        print(f"exported {min(i + 8, len(pids))}/{len(pids)}", flush=True)
    json.dump({"channel_names": {"0": "DCE_early_z"}, "labels": {"background": 0, "ftv": 1}, "numTraining": n_tr,
               "file_ending": ".nii.gz"}, open(RAW / "dataset.json", "w"))
    shutil.rmtree(DL, ignore_errors=True)


def dice(a, b):
    s = a.sum() + b.sum()
    return 2 * (a & b).sum() / s if s else 1.0


def evaluate():
    pred = Path(os.environ["H4_PRED"])
    rows = []
    for f in sorted((RAW / "labelsTs").glob("*.nii.gz")):
        pid = f.name.replace("ISPY2_", "").replace(".nii.gz", "")
        pf = pred / f.name
        if not pf.exists():
            continue
        lab, p = arr(sitk.ReadImage(str(f))).astype(bool), arr(sitk.ReadImage(str(pf))).astype(bool)
        rows.append({"patient_id": int(pid), "t3seg_ml": p.sum() / 1000.0, "ftv_ml_iso": lab.sum() / 1000.0, "dice_vs_ftv": dice(p, lab)})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "preds/h4_t3seg_cal.csv", index=False)
    print(out.describe().round(3).to_string())


if __name__ == "__main__":
    {"export": export, "evaluate": evaluate}[sys.argv[1]]()
