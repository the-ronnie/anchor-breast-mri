"""B5: four-visit Siamese CNN (anchor_seq) vs its T0 + T3 control on the same 64^3 crops (anchor_t0t3_64) vs the frozen
Tier 3 Siamese (anchor, 96^3 T0 + T3). The pre-registered v2 decision used cal only (reports/v2_results.md); the test
and I-SPY 1 rows here are an exploratory, logged look (gate "b5").

  python scripts/b5_evaluate.py --reason "..."
Inputs: preds/{anchor,anchor_t0t3_64,anchor_seq}.csv, preds/{anchor_t0t3_64,anchor_seq}_ext_ispy1.csv,
preds/ext_ispy1_scores.csv (frozen Siamese on I-SPY 1 + labels).
Outputs: reports/b5_results.md
"""
import argparse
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
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402
from v2_evaluate import ALPHA, halves  # noqa: E402

MODELS = {"anchor": "frozen Siamese (T0 + T3, 96³)", "anchor_t0t3_64": "control (T0 + T3, 64³)",
          "anchor_seq": "four-visit (T0–T3, 64³)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reason", required=True)
    a = ap.parse_args()
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "b5",
                                 "preds/{anchor,anchor_t0t3_64,anchor_seq}.csv (test) + I-SPY 1", a.reason])
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "anchor"]].set_index("patient_id")
    for m in ("anchor_t0t3_64", "anchor_seq"):
        e[m] = pd.read_csv(ROOT / f"preds/{m}_ext_ispy1.csv").set_index("patient_id").score
    y1 = e.y.values.astype(int)
    L = ["# B5: four-visit deep model", "", "Pre-registered decision (cal only): see [v2_results.md](v2_results.md). "
         "Test and I-SPY 1 rows are exploratory (one logged look). CRC α = 0.10, threshold from I-SPY 2 cal.", "",
         "| Model | Cal AUROC | Cal halves: % pCR cleared | Test AUROC (95% CI) | Test: missed / residual (FNR) | Test: % pCR cleared "
         "| I-SPY 1 AUROC | I-SPY 1: missed / residual (FNR) | I-SPY 1: % pCR cleared |", "|---|---|---|---|---|---|---|---|---|"]
    for m, label in MODELS.items():
        d = pd.read_csv(ROOT / f"preds/{m}.csv")
        cal, te = d[d.split == "cal"], d[d.split == "test"]
        lam = crc_threshold(cal.score[cal.y == 1].values, ALPHA)
        h = halves(cal.score.values, cal.y.values)
        row = [label, f"{roc_auc_score(cal.y, cal.score):.3f}", f"{100 * h[1]:.0f}%"]
        for y, s, ci in ((te.y.values, te.score.values, True), (y1, e[m].values, False)):
            ok = np.isfinite(s); y, s = y[ok], s[ok]
            c = s < lam; fn, n1 = int((c & (y == 1)).sum()), int((y == 1).sum())
            auc = bootstrap_ci(y, s) if ci else (roc_auc_score(y, s),)
            row += [f"{auc[0]:.3f}" + (f" ({auc[1]:.2f}–{auc[2]:.2f})" if ci else ""), f"{fn}/{n1} = {fn / n1:.3f}",
                    f"{100 * (c & (y == 0)).sum() / (y == 0).sum():.0f}%"]
        L.append("| " + " | ".join(row) + " |")
    sd = {m: pd.read_csv(ROOT / f"preds/{m}_seeds.csv").filter(like="seed").std(axis=1).mean() for m in ("anchor_t0t3_64", "anchor_seq")}
    L += ["", "Seed spread (mean SD of the 5 seed scores per cal / test patient): "
          + ", ".join(f"{MODELS[m]} {v:.3f}" for m, v in sd.items()) + "."]
    (ROOT / "reports/b5_results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
