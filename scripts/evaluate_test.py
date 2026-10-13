"""The ONLY script allowed to score the I-SPY 2 test split (runbook E4).

Rules:
  - run only at a tier gate (Tier 1 gate, Tier 2 gate, final), never while tuning;
  - thresholds come from the cal split (conformal risk control), never from test;
  - every run is appended to reports/test_access_log.csv (who/when/which model/why).

Usage:
  python scripts/evaluate_test.py preds/<model>.csv --gate "tier2" --reason "minimum-bar check"
"""
import argparse
import csv
import datetime as dt
import getpass
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import apply_threshold, crc_threshold, np_umbrella_threshold, rule_out_metrics  # noqa: E402
from anchor.eval.metrics import clopper_pearson, summary  # noqa: E402
from anchor.io import preds as P  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("pred_file")
ap.add_argument("--gate", required=True, choices=["tier1", "tier2", "tier3", "final"])
ap.add_argument("--reason", required=True)
a = ap.parse_args()

df = P.read(a.pred_file)
cal, test = df[df.split == "cal"], df[df.split == "test"]
if test.empty:
    sys.exit("no test rows in this prediction file")

log = ROOT / "reports" / "test_access_log.csv"
new = not log.exists()
with log.open("a", newline="") as fh:
    w = csv.writer(fh)
    if new:
        w.writerow(["utc_time", "user", "gate", "pred_file", "reason"])
    w.writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), a.gate, a.pred_file, a.reason])

res = {"gate": a.gate, "model": a.pred_file, "test": summary(test.y.values, test.score.values) | {"n": len(test)}}
pos = cal.score[cal.y == 1].values
for alpha in (0.10, 0.05):
    for name, lam in (("crc", crc_threshold(pos, alpha)), ("np_delta05", np_umbrella_threshold(pos, alpha, 0.05))):
        m = rule_out_metrics(apply_threshold(test.score.values, lam), test.y.values)
        n_pos = int((test.y == 1).sum())
        m["fnr_ci95"] = clopper_pearson(m["fn"], n_pos)
        res[f"alpha={alpha}_{name}"] = {"lambda": lam} | m
print(json.dumps(res, indent=1, default=float))
