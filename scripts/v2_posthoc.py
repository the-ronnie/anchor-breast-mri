"""Post hoc (after the v2 unlock): why does ANCHOR v2 miss more on I-SPY 1 (11/82) than the frozen ANCHOR (8/82)?

1. Label-free shift screen (A6 recipe) of the 7 trajectory features v2 adds: SMD and domain AUROC, I-SPY 2 vs I-SPY 1.
2. One-sided exact binomial test of the I-SPY 1 miss count against alpha = 0.10.
3. v2 with the A3 OOF-augmented pooled threshold (CRC on I-SPY 2 cal + train out-of-fold scores), the most robust
   threshold externally in A3; I-SPY 2 test and I-SPY 1, overall and per subtype.
Inputs: preds/ANCHOR_v2.csv, preds/ANCHOR_v2_ext_ispy1.csv, four-visit features (I-SPY 2, I-SPY 1).
Outputs: reports/v2_posthoc.md. Logged as gate "v2_posthoc".
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from a6_transportability import screen  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402
from v2_evaluate import ALPHA, SUBS, TRAJ, merged  # noqa: E402


def cleared(lam, d):
    out = []
    for g in ["All"] + SUBS:
        m = np.ones(len(d), bool) if g == "All" else (d.subtype == g).values
        y, c = d.y.values[m].astype(int), d.score.values[m] < lam
        fn, n1, n0 = int((c & (y == 1)).sum()), int((y == 1).sum()), int((y == 0).sum())
        out.append(f"{fn}/{n1} ({100 * (c & (y == 0)).sum() / max(n0, 1):.0f}%)")
    return out


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "v2_posthoc",
                                 "preds/ANCHOR_v2.csv (test) + preds/ANCHOR_v2_ext_ispy1.csv",
                                 "Post hoc: shift screen of trajectory features, binomial test, OOF-augmented pooled threshold"])
    d2 = merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features")
    d1 = merged(ROOT / "data/derived_ispy1/features_table.csv", ROOT / "data/derived_ispy1/long/features")
    sc = screen(d2, d1, TRAJ)
    L = ["# ANCHOR v2: post hoc analyses (after the one logged v2 look)", "",
         "Not pre-registered. Explains the I-SPY 1 result in [v2_results.md](v2_results.md); does not replace it.", "",
         "## 1. Shift screen of the trajectory features (no labels; A6 recipe, flag |SMD| > 0.5 or domain AUROC > 0.70)", "",
         "| Feature | I-SPY 2 median | I-SPY 1 median | SMD | Domain AUROC | Flag |", "|---|---|---|---|---|---|"]
    for r in sc.itertuples():
        L.append(f"| {r.feature} | {r.ispy2_median:.3g} | {r.ispy1_median:.3g} | {r.smd:+.2f} | {r.domain_auc:.2f} | {'yes' if r.flag else ''} |")
    v = pd.read_csv(ROOT / "preds/ANCHOR_v2.csv")
    e = pd.read_csv(ROOT / "preds/ANCHOR_v2_ext_ispy1.csv")
    cal, te, tr = v[v.split == "cal"], v[v.split == "test"], v[v.split == "train"]
    lam = crc_threshold(cal.score[cal.y == 1].values, ALPHA)
    fn1, n1 = int(((e.score < lam) & (e.y == 1)).sum()), int((e.y == 1).sum())
    p = binomtest(fn1, n1, ALPHA, alternative="greater").pvalue
    lo, hi = clopper_pearson(fn1, n1)
    L += ["", "## 2. Is the I-SPY 1 miss rate above α?", "",
          f"v2 misses {fn1}/{n1} = {fn1 / n1:.3f} (95% CI {lo:.3f}–{hi:.3f}); one-sided exact binomial test against α = 0.10: p = {p:.2f}."]
    pool = pd.concat([cal, tr])
    lam_aug = crc_threshold(pool.score[pool.y == 1].values, ALPHA)
    L += ["", "## 3. OOF-augmented pooled threshold (A3)", "",
          f"λ: cal only {lam:.3f} (pre-registered); cal + train OOF {lam_aug:.3f} ({int((pool.y == 1).sum())} residual cases).", "",
          "Cells: missed / residual (% pCR cleared).", "",
          "| Threshold | Cohort | All | " + " | ".join(SUBS) + " |", "|---|---|---|" + "---|" * len(SUBS)]
    for name, lm in (("cal only (pre-registered)", lam), ("cal + train OOF", lam_aug)):
        for coh, d in (("I-SPY 2 test", te), ("I-SPY 1", e)):
            L.append(f"| {name} | {coh} | " + " | ".join(cleared(lm, d)) + " |")
    (ROOT / "reports/v2_posthoc.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
