"""P4: an abbreviated-protocol ANCHOR (pre-contrast + early post-contrast only; no late phase).

Abbreviated breast MRI (pre + 1-2 early post-contrast phases, ~10 min) is cheaper and common in lower-resource centres.
Of the 15 ANCHOR-tab-core inputs only two need the late phase: bed SER and bed washout (FTV, PE, shape, bed residue
use pre + early). A6 also flagged exactly these two as definition-shifted on I-SPY 1 (3-6-phase DCE, later "late"
phase), so dropping them may cost little internally and help transfer.
Models (L2 logistic, refit on I-SPY 2 train exactly as the frozen recipe; CRC alpha = 0.10 on I-SPY 2 cal):
  tab-core (15, reproduces the frozen model) vs tab-core-AP (13); v2-tab (22) vs v2-AP (20).
Evaluation: cal AUROC and cal halves (no test data); I-SPY 1 and NACT-Pilot (labels already unlocked; logged "p4").
Outputs: reports/p4_abbreviated.md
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
from a6_transportability import design  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402
from v2_evaluate import CORE, TRAJ, halves, merged  # noqa: E402
import evaluate_nact as EN  # noqa: E402
from sklearn.linear_model import LogisticRegressionCV  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

LATE = ["bed_T3_ser_mean", "bed_T3_washout"]
ALPHA = 0.10


def fit(tr, cols):
    X = design(tr, cols); med = X.median(); X = X.fillna(med)
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000)).fit(X.values, tr.y.values)
    return lambda d: m.predict_proba(design(d, cols, list(X.columns), med).values)[:, 1]


def ext(sc, lam, d):
    y = d.y.values.astype(int); s = sc(d); c = s < lam
    fn, n1, n0 = int((c & (y == 1)).sum()), int((y == 1).sum()), int((y == 0).sum())
    lo, hi = clopper_pearson(fn, n1)
    auc = f"{roc_auc_score(y, s):.3f}" if n0 >= 5 else "–"
    return f"{auc} | {fn}/{n1} = {fn / n1:.3f} ({lo:.3f}–{hi:.3f}) | {100 * (c & (y == 0)).sum() / n0:.0f}% ({int((c & (y == 0)).sum())}/{n0})"


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "p4",
                                 "I-SPY 1 + NACT-Pilot labels", "P4 abbreviated-protocol tabular models"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id")
    tr, ca = d2[d2.split == "train"], d2[d2.split == "cal"]
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype"]]
    d1 = e1.merge(merged(ROOT / "data/derived_ispy1/features_table.csv", ROOT / "data/derived_ispy1/long/features"), on="patient_id")
    fn_, _ = EN.load_nact()
    dn = EN.read_labels().dropna(subset=["y", "subtype"])[["patient_id", "y", "subtype"]].merge(fn_, on="patient_id")
    dn["log_T0_ftv"], dn["log_T3_ftv"] = np.log1p(dn.T0_ftv_ml), np.log1p(dn.T3_ftv_ml)
    for t in TRAJ:
        if t not in dn:
            dn[t] = np.nan
    ref = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    models = {"tab-core (15, frozen inputs)": CORE, "tab-core-AP (13, no late phase)": [c for c in CORE if c not in LATE],
              "v2-tab (22)": CORE + TRAJ, "v2-AP (20, no late phase)": [c for c in CORE + TRAJ if c not in LATE]}
    L = ["# P4: abbreviated-protocol ANCHOR (no late post-contrast phase)", "",
         f"Late-phase inputs removed: {', '.join(LATE)}. Thresholds: CRC α = 0.10 on I-SPY 2 cal. No test data. "
         f"NACT-Pilot: {len(dn)} labelled patients with ≥ 3 DCE phases; v2 models there have no T1 / T2 features (training-median imputed).", "",
         "| Model | Cal AUROC | Cal halves: FNR / % pCR cleared | I-SPY 1 AUROC | I-SPY 1 missed / residual (FNR, 95% CI) | I-SPY 1 % pCR cleared "
         "| NACT AUROC | NACT missed / residual | NACT % pCR cleared |", "|---|---|---|---|---|---|---|---|---|"]
    for name, cols in models.items():
        sc = fit(tr, cols)
        s_cal = sc(ca)
        if name.startswith("tab-core (15"):
            dmax = np.abs(s_cal - ref.score.reindex(ca.patient_id).values).max()
            L.insert(4, f"Refit check: tab-core reproduces the frozen ANCHOR-tab-core cal scores to {dmax:.1e}.\n")
        lam = crc_threshold(s_cal[ca.y.values == 1], ALPHA)
        h = halves(s_cal, ca.y.values)
        L.append(f"| {name} | {roc_auc_score(ca.y, s_cal):.3f} | {h[0]:.3f} / {100 * h[1]:.0f}% | {ext(sc, lam, d1)} | {ext(sc, lam, dn)} |")
    (ROOT / "reports/p4_abbreviated.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
