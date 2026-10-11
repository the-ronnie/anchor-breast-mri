"""Freeze the I-SPY 2 development split (runbook E1).

Input : data/clinical/cohort_v0.csv (clinical sheet joined with IDC availability)
Output: splits/ispy2_split_v1.csv  (patient_id, subtype, pcr, y, split, cv_fold)

Eligible = has VOLSER analysis masks at T0 and T3 and a pCR label.
60/20/20 train/cal/test, stratified by subtype x pCR; 5 CV folds inside train.
Run once; the output is committed and never regenerated.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
root = Path(__file__).resolve().parents[1]
out = root / "splits" / "ispy2_split_v1.csv"
if out.exists() and "--force" not in sys.argv:
    sys.exit(f"{out} exists and is frozen; refusing to overwrite (use --force only if never used)")

m = pd.read_csv(root / "data" / "clinical" / "cohort_v0.csv")
m = m[(m.t0_mask == 1) & (m.t3_mask == 1) & m.pCR.notna()].copy()
m["y"] = 1 - m.pCR.astype(int)  # 1 = residual disease
rng = np.random.default_rng(SEED)

rows = []
for (_, _), g in m.groupby(["subtype", "pCR"]):
    ids = g.Patient_ID.to_numpy()
    rng.shuffle(ids)
    n = len(ids)
    n_tr, n_cal = int(round(0.6 * n)), int(round(0.2 * n))
    for i, pid in enumerate(ids):
        split = "train" if i < n_tr else "cal" if i < n_tr + n_cal else "test"
        fold = i % 5 if split == "train" else -1
        rows.append((pid, split, fold))
s = pd.DataFrame(rows, columns=["patient_id", "split", "cv_fold"])
s = s.merge(m[["Patient_ID", "subtype", "pCR", "y", "collection_id"]],
            left_on="patient_id", right_on="Patient_ID").drop(columns="Patient_ID")
s = s.rename(columns={"pCR": "pcr"}).sort_values("patient_id")
out.parent.mkdir(exist_ok=True)
s.to_csv(out, index=False)
print(s.groupby(["split"]).agg(n=("patient_id", "size"), residual=("y", "sum"), pcr_rate=("pcr", "mean")).round(3))
print(s.pivot_table(index="subtype", columns="split", values="patient_id", aggfunc="count"))
