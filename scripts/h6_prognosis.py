"""H6: does the ANCHOR score carry prognostic information beyond pCR / RCB? I-SPY 1 recurrence-free survival (RFS).

Cox proportional hazards (statsmodels PHReg) on the 112 labelled I-SPY 1 patients (labels already unlocked, so
descriptive; logged as gate "h6"):
  RFS ~ ANCHOR score (per SD); + pCR; + RCB class; and within residual-disease patients only.
Harrell's C for pCR, RCB, ANCHOR, and their combinations (linear predictor of the fitted Cox model).
Run with the laptop imaging env (statsmodels):  ~/anchor_work/nactenv/bin/python scripts/h6_prognosis.py
Outputs: reports/h6_prognosis.md
"""
import csv
import datetime as dt
import getpass
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.duration.hazard_regression import PHReg

ROOT = Path(__file__).resolve().parents[1]
LOCKED = ROOT / "data/locked/I-SPY-1-All-Patient-Clinical-and-Outcome-Data.xlsx"


def cindex(t, e, risk):
    n_ok = n_all = 0.0
    for i in np.where(e == 1)[0]:
        later = t > t[i]
        n_all += later.sum()
        n_ok += (risk[i] > risk[later]).sum() + 0.5 * (risk[i] == risk[later]).sum()
    return n_ok / n_all


def cox(d, cols, label):
    X = d[cols].astype(float).values
    m = PHReg(d.time.values, X, status=d.event.values, ties="efron").fit()
    hr, ci, p = np.exp(m.params), np.exp(m.conf_int()), m.pvalues
    terms = "; ".join(f"{c}: HR {hr[i]:.2f} ({ci[i][0]:.2f}–{ci[i][1]:.2f}), p = {p[i]:.3f}" for i, c in enumerate(cols))
    return f"| {label} | {len(d)} ({int(d.event.sum())}) | {terms} | {cindex(d.time.values, d.event.values, X @ m.params):.3f} |"


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "h6",
                                 "I-SPY 1 labels + RFS", "H6 prognostic value of the ANCHOR score (descriptive)"])
    o = pd.read_excel(LOCKED, sheet_name="TCIA Outcomes Subset")
    o = o.assign(patient_id="ISPY1_" + o.SUBJECTID.astype(int).astype(str))[["patient_id", "RFS", "rfs_ind", "RCBClass"]]
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "ANCHOR_fused"]]
    d = e.merge(o, on="patient_id").dropna(subset=["RFS", "rfs_ind", "ANCHOR_fused"]).rename(columns={"RFS": "time", "rfs_ind": "event"})
    d["event"] = d.event.astype(int)
    d["anchor_sd"] = (d.ANCHOR_fused - d.ANCHOR_fused.mean()) / d.ANCHOR_fused.std()
    d["residual"] = d.y.astype(int)
    L = ["# H6: is the ANCHOR score prognostic beyond pCR / RCB? (I-SPY 1 RFS, descriptive)", "",
         f"{len(d)} labelled I-SPY 1 patients with RFS ({int(d.event.sum())} events; median follow-up time {d.time.median():.0f} days). "
         "Cox proportional hazards; ANCHOR score standardised (HR per SD).", "",
         "| Model | Patients (events) | Terms | Harrell's C |", "|---|---|---|---|",
         cox(d, ["residual"], "pCR status only (residual = 1)"),
         cox(d, ["anchor_sd"], "ANCHOR score only"),
         cox(d, ["residual", "anchor_sd"], "pCR status + ANCHOR")]
    r = d.dropna(subset=["RCBClass"])
    L += [cox(r, ["RCBClass"], "RCB class only (0–3)"), cox(r, ["RCBClass", "anchor_sd"], "RCB class + ANCHOR")]
    res = d[d.residual == 1]
    L += [cox(res, ["anchor_sd"], "Residual-disease patients only: ANCHOR"),
          cox(res.dropna(subset=["RCBClass"]), ["RCBClass", "anchor_sd"], "Residual-disease patients only: RCB + ANCHOR")]
    (ROOT / "reports/h6_prognosis.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
