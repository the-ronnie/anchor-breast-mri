"""Shared loaders for the FUTURE-AI trustworthiness analyses (scripts/y1_* ... y5_*).

All analyses are post hoc and descriptive: they re-use already-unlocked predictions (frozen ANCHOR, tag tier3-freeze) and
never re-train the frozen model. Each script appends one row to reports/test_access_log.csv (see log_access)."""
import csv
import datetime as dt
import getpass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAM = 0.4764258751172245          # frozen CRC threshold, alpha = 0.10, I-SPY 2 cal (reports/tier3_gate.md)
ALPHA = 0.10
VENDOR = {"GE MEDICAL SYSTEMS": "GE", "SIEMENS": "Siemens", "Philips Medical Systems": "Philips"}


def log_access(gate, files, reason):
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), gate, files, reason])


def fused():
    """Frozen ANCHOR scores for I-SPY 2 (train out-of-fold, cal, test) with y, subtype."""
    return pd.read_csv(ROOT / "preds/ANCHOR_fused.csv")


def external():
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv").rename(columns={"ANCHOR_fused": "score"})
    e2 = pd.read_csv(ROOT / "preds/ext_nact_scores.csv").rename(columns={"ANCHOR_fused": "score"})
    return e1, e2


def attrs():
    """I-SPY 2 patient attributes: age band, race group, arm, scanner vendor (pre-surgery DCE)."""
    c = pd.read_csv(ROOT / "data/derived/ispy2_clinical_extra.csv")
    sc = pd.read_csv(ROOT / "data/derived/scanner_table.csv")
    sc = sc[sc.cohort == "ispy2"].assign(patient_id=lambda x: x.patient_id.astype(int))
    sc["vendor"] = sc.Manufacturer_T3.map(VENDOR).fillna("other")
    d = c.merge(sc[["patient_id", "vendor"]], on="patient_id", how="left")
    d["age_band"] = pd.cut(d.age_at_screening, [0, 39.5, 49.5, 59.5, 200], labels=["<40", "40-49", "50-59", "60+"])
    r = d.race.fillna("Unknown")
    d["race_group"] = np.where(r.str.contains(";|,"), "Multiple", np.where(r == "White", "White", np.where(r == "Black or African American", "Black",
                       np.where(r == "Asian", "Asian", "Other/unknown"))))
    d["hispanic"] = d.ethnicity.fillna("Unknown")
    return d[["patient_id", "arm", "age_at_screening", "age_band", "race_group", "hispanic", "vendor"]]


def cp(k, n, a=0.05):
    from scipy.stats import beta
    lo = beta.ppf(a / 2, k, n - k + 1) if k else 0.0
    hi = beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0
    return float(lo), float(hi)


def rule_metrics(score, y, lam=LAM):
    """Rule-out as a diagnostic test. Positive class = residual disease. 'Cleared' = test-negative (score < lam)."""
    score, y = np.asarray(score, float), np.asarray(y, int)
    neg = score < lam
    tp, fn = int((~neg & (y == 1)).sum()), int((neg & (y == 1)).sum())
    tn, fp = int((neg & (y == 0)).sum()), int((~neg & (y == 0)).sum())
    return dict(n=len(y), n_pos=tp + fn, n_neg=tn + fp, tp=tp, fn=fn, tn=tn, fp=fp,
                sens=tp / max(tp + fn, 1), spec=tn / max(tn + fp, 1),
                ppv=tp / max(tp + fp, 1), npv=tn / max(tn + fn, 1), cleared=int(neg.sum()))
