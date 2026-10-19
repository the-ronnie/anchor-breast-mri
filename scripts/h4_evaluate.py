"""H4 (pre-registered: reports/round5_preregistration.md): does a segmenter trained on post-treatment scans fix the
segmentation shift (B3)?

Inputs: preds/h4_t3seg_cal.csv (scripts/h4_t3_segmenter.py evaluate on Ada: t3seg_ml, ftv_ml_iso, dice_vs_ftv per cal
patient), data/derived/features_table.csv (MAMA-MIA pre-treatment nnU-Net nn_T3_*, tumour-bed features), frozen
tab-core / ANCHOR scores. I-SPY 2 cal only (no test data). Endpoints on the same cal patients:
  1. share of pCR patients with predicted "tumour" > 0.1 mL;  2. Dice vs FTV;
  3. AUROC of the volume for residual disease;  4. certified yield at CRC alpha = 0.10 (200 cal halves).
Logged as gate "h4". Outputs: reports/h4_t3_segmenter.md
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from v2_evaluate import halves  # noqa: E402

MIN_ML = 0.1


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "h4",
                                 "I-SPY 2 cal labels", "H4 post-treatment segmenter per reports/round5_preregistration.md"])
    h = pd.read_csv(ROOT / "preds/h4_t3seg_cal.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    ft = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"}).assign(patient_id=lambda x: x.patient_id.astype(str))
    sc = lambda f: pd.read_csv(ROOT / f"preds/{f}.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id").score  # noqa: E731
    d = sp[sp.split == "cal"].merge(h, on="patient_id").merge(
        ft[["patient_id", "nn_T3_ml", "nn_T3_dice_vs_ftv", "T3_ftv_ml", "bed_resid_ftv_ml"]], on="patient_id", how="left")
    d["tab_core"], d["anchor"] = sc("ANCHOR_tab_core").reindex(d.patient_id).values, sc("ANCHOR_fused").reindex(d.patient_id).values
    n_cal = int((sp.split == "cal").sum())
    y = d.y.values.astype(int); pcr = y == 0
    L = ["# H4: a segmenter trained on post-treatment (T3) scans", "",
         "Pre-registration: [round5_preregistration.md](round5_preregistration.md). nnU-Net v2 3d_fullres, 250 epochs, fold \"all\", "
         "trained on I-SPY 2 train T3 scans with the trial's T3 FTV mask as label; evaluated on I-SPY 2 cal. No test data.", "",
         f"Cal patients with a prediction: {len(d)} of {n_cal} ({int((y == 1).sum())} residual, {int(pcr.sum())} pCR).", "",
         "## Segmentation (endpoints 1–2)", "",
         f"| Segmenter | pCR patients with \"tumour\" > {MIN_ML} mL | Dice vs FTV, median (IQR) | Dice vs FTV, residual only |", "|---|---|---|---|"]
    for name, vol, dc in (("post-treatment nnU-Net (H4)", "t3seg_ml", "dice_vs_ftv"),
                          ("MAMA-MIA pre-treatment nnU-Net", "nn_T3_ml", "nn_T3_dice_vs_ftv"),
                          ("trial FTV (the label itself)", "ftv_ml_iso", None)):
        v = d[vol].values; ok = np.isfinite(v) & pcr
        pc = f"{100 * (v[ok] > MIN_ML).mean():.0f}% ({int((v[ok] > MIN_ML).sum())}/{int(ok.sum())})"
        if dc:
            q = d[dc].quantile([.5, .25, .75]).values; r = d.loc[y == 1, dc].median()
            L.append(f"| {name} | {pc} | {q[0]:.2f} ({q[1]:.2f}–{q[2]:.2f}) | {r:.2f} |")
        else:
            L.append(f"| {name} | {pc} | – | – |")
    L += ["", "## As a rule-out score (endpoints 3–4; CRC α = 0.10, 200 random cal halves)", "",
          "| Score | n | AUROC | Mean FNR | % pCR cleared |", "|---|---|---|---|---|"]
    yields = {}
    for name, col in (("post-treatment nnU-Net volume (H4)", "t3seg_ml"), ("MAMA-MIA nnU-Net T3 volume", "nn_T3_ml"),
                      ("tumour-bed residue (bed_resid_ftv_ml)", "bed_resid_ftv_ml"), ("trial T3 FTV", "T3_ftv_ml"),
                      ("frozen tab-core (bed features)", "tab_core"), ("frozen ANCHOR", "anchor")):
        s = d[col].values.astype(float); ok = np.isfinite(s)
        fnr, yl = halves(s[ok], y[ok])
        yields[col] = yl
        L.append(f"| {name} | {int(ok.sum())} | {roc_auc_score(y[ok], s[ok]):.3f} | {fnr:.3f} | {100 * yl:.0f}% |")
    called = 100 * (d.t3seg_ml.values[pcr] > MIN_ML).mean()
    gap = 100 * (yields["t3seg_ml"] - yields["bed_resid_ftv_ml"])
    verdict = called < 50 and gap >= -5
    L += ["", "## Reading (pre-registered rule)", "",
          f"- Post-treatment segmenter calls \"tumour\" in {called:.0f}% of pCR patients (criterion < 50%).",
          f"- Its yield vs the tumour-bed residue: {gap:+.0f} points (\"matches\" taken as no more than 5 points lower; "
          "this cut-off was fixed when writing this script, before the H4 predictions existed); "
          f"vs the full tab-core model: {100 * (yields['t3seg_ml'] - yields['tab_core']):+.0f} points.",
          f"- Note: the label itself (trial FTV) exceeds {MIN_ML} mL in {100 * (d.ftv_ml_iso.values[pcr] > MIN_ML).mean():.0f}% of pCR "
          "patients, so a segmenter that learns FTV perfectly cannot go far below that on endpoint 1.",
          "- " + ("**Segmentation failure is a training-data problem**: a segmenter trained on post-treatment labels fixes it."
                  if verdict else "**The tumour-bed approach remains the better route.**")]
    (ROOT / "reports/h4_t3_segmenter.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
