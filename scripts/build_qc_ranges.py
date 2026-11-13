"""Build reports/qc_ranges.json: aggregate percentiles (0.5, 99.5, min, max) of the I-SPY 2 TRAINING features used by anchor.qc. No patient-level data are written."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
f = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
tr = sp[sp.split == "train"].merge(f, on="patient_id")
cols = ["T0_ftv_ml", "T3_ftv_ml", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity", "pch_ftv_ml", "pch_ftv_ld_mm", "bed_resid_ftv_ml",
        "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]
out = {c: {"p0.5": float(np.nanpercentile(tr[c], 0.5)), "p99.5": float(np.nanpercentile(tr[c], 99.5)), "min": float(tr[c].min()), "max": float(tr[c].max()), "n": int(tr[c].notna().sum())} for c in cols}
out["_meta"] = {"source": "I-SPY 2 train split (n=%d), frozen split v1" % len(tr), "note": "aggregate percentiles only"}
(ROOT / "reports/qc_ranges.json").write_text(json.dumps(out, indent=1))
print(len(cols), "features,", len(tr), "training patients")
