"""Tier 2 (T2.1-T2.3): calibration + certified rule-out on prediction files.

For each preds/<model>.csv:
  - fit Platt (logistic) recalibration on the cal split
  - conformal risk control (plain + Mondrian by subtype) and NP-umbrella
    thresholds at alpha = 0.05, 0.10, fitted on cal
  - variance analysis: pool cal+test? NO - the test split stays untouched until
    the gate. Instead: 200 random 50/50 re-splits of the CAL set (fit on one
    half, evaluate on the other) to show the spread of yield and FNR.
  - yield-vs-alpha curve on cal halves
Outputs: reports/tier2_rule_out.md, reports/tier2_curves.csv
The actual test-split numbers come only from scripts/evaluate_test.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import (apply_threshold, crc_threshold, mondrian_thresholds,  # noqa: E402
                                  np_umbrella_threshold, rule_out_metrics)
from anchor.io import preds as P  # noqa: E402


def platt(train_s, train_y):
    lr = LogisticRegression().fit(np.log(np.clip(train_s, 1e-6, 1 - 1e-6) / (1 - np.clip(train_s, 1e-6, 1 - 1e-6)))[:, None], train_y)
    return lambda s: lr.predict_proba(np.log(np.clip(s, 1e-6, 1 - 1e-6) / (1 - np.clip(s, 1e-6, 1 - 1e-6)))[:, None])[:, 1]


def resplit(cal, alpha, kind, n=200, seed=0):
    rng = np.random.default_rng(seed)
    res = []
    for _ in range(n):
        idx = rng.permutation(len(cal)); h = len(cal) // 2
        a, b = cal.iloc[idx[:h]], cal.iloc[idx[h:]]
        if kind == "crc":
            lam = crc_threshold(a.score[a.y == 1], alpha); cl = apply_threshold(b.score, lam)
        elif kind == "mondrian":
            lam = mondrian_thresholds(a.score, a.y, a.subtype, alpha, min_pos=15); cl = apply_threshold(b.score, lam, b.subtype)
        else:
            lam = np_umbrella_threshold(a.score[a.y == 1], alpha, 0.10); cl = apply_threshold(b.score, lam)
        res.append(rule_out_metrics(cl, b.y))
    d = pd.DataFrame(res)
    return {"fnr_mean": d.fnr.mean(), "fnr_p90": d.fnr.quantile(0.9), "yield_mean": d.yield_all.mean(),
            "yield_pcr_mean": d.yield_pcr.mean(), "yield_p10": d.yield_all.quantile(0.1), "frac_zero_yield": (d.cleared == 0).mean()}


def main(files):
    lines = ["# Tier 2: certified rule-out on the calibration split (test untouched)", "",
             "Each row: thresholds fitted on a random half of cal, evaluated on the other half, 200 repeats.", "",
             "| Model | Method | α | mean FNR | 90th pct FNR | mean yield (all) | mean yield (pCR) | runs with zero yield |",
             "|---|---|---|---|---|---|---|---|"]
    curves = []
    for f in files:
        d = P.read(f)
        tr, cal = d[d.split == "train"], d[d.split == "cal"].copy()
        cal["score"] = platt(tr.score.values, tr.y.values)(cal.score.values)  # recalibrate on train OOF
        name = Path(f).stem
        for alpha in (0.05, 0.10):
            for kind in ("crc", "mondrian", "np_d10"):
                r = resplit(cal, alpha, kind)
                lines.append(f"| {name} | {kind} | {alpha} | {r['fnr_mean']:.3f} | {r['fnr_p90']:.3f} | {r['yield_mean']:.3f} | "
                             f"{r['yield_pcr_mean']:.3f} | {r['frac_zero_yield']:.2f} |")
        for alpha in np.round(np.arange(0.02, 0.31, 0.02), 2):
            r = resplit(cal, alpha, "crc", n=100)
            curves.append({"model": name, "alpha": alpha, **r})
    (ROOT / "reports/tier2_rule_out.md").write_text("\n".join(lines) + "\n")
    pd.DataFrame(curves).to_csv(ROOT / "reports/tier2_curves.csv", index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1:] or sorted(str(p) for p in (ROOT / "preds").glob("B*.csv")))
