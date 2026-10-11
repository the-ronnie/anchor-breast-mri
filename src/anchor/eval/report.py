"""Evaluation harness (T1.9): one metric table for any prediction file.

Reads preds/<model>.csv (format in anchor.io.preds) and reports, for the
non-test splits only:
  - train out-of-fold and cal: AUROC/AUPRC (bootstrap CI), Brier
  - certified rule-out fitted on cal (CRC, alpha = 0.05 / 0.10), with its
    *in-sample* yield on cal shown for orientation only
The test split is evaluated exclusively by scripts/evaluate_test.py (E4).

Usage: python -m anchor.eval.report preds/prelim_B2b_multifeature_subtype.csv
"""
from __future__ import annotations

import json
import sys

import numpy as np

from anchor.conformal.crc import apply_threshold, crc_threshold, np_umbrella_threshold, rule_out_metrics
from anchor.eval.metrics import summary
from anchor.io import preds as P


def evaluate(path: str, alphas=(0.05, 0.10), n_boot: int = 2000) -> dict:
    df = P.read(path)
    if (df.split == "test").any():
        df = df[df.split != "test"]  # never evaluated here
    out = {"file": path}
    for sp in ("train", "cal"):
        d = df[df.split == sp]
        if len(d) and d.y.nunique() == 2:
            out[sp] = summary(d.y.values, d.score.values, n_boot=n_boot) | {"n": int(len(d))}
    cal = df[df.split == "cal"]
    if len(cal):
        pos = cal.score[cal.y == 1].values
        out["rule_out"] = {}
        for a in alphas:
            lam = crc_threshold(pos, a)
            lam_hp = np_umbrella_threshold(pos, a, 0.05)
            m = rule_out_metrics(apply_threshold(cal.score.values, lam), cal.y.values)
            out["rule_out"][f"alpha={a}"] = {"lambda_crc": lam, "lambda_np_delta05": lam_hp,
                                             "cal_in_sample": {k: (round(v, 4) if isinstance(v, float) else v)
                                                               for k, v in m.items()}}
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(json.dumps(evaluate(p), indent=1, default=lambda x: float(x) if isinstance(x, np.floating) else str(x)))
