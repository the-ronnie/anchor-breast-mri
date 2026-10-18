"""G7 (pre-registered: reports/g7_preregistration.md): ANCHOR v2 and v2-TN-guard on NACT-Pilot.

v2 is refit exactly as in scripts/v2_evaluate.py (I-SPY 2 train; CRC alpha = 0.10 on I-SPY 2 cal). The guard uses
the frozen ANCHOR (fused) score for TN patients and the v2 score otherwise, with one CRC threshold on cal.
Needs data/derived_nact/long/features (anchor.longitudinal --cohort nact). Logged as gate "g7".
Outputs: reports/g7_nact_v2.md, preds/ANCHOR_v2_ext_nact.csv
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegressionCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402
import evaluate_nact as EN  # noqa: E402
from v2_evaluate import (ALPHA, DELTA, SUBS, STAGED_HEAD, TRAJ, add_s2, design, halves, merged, staged_row,  # noqa: E402
                         t2frame)

LN = ROOT / "data/derived_nact/long/features"


def nact_frame():
    import json
    f, _ = EN.load_nact()
    f = f.assign(log_T0_ftv=np.log1p(f.T0_ftv_ml), log_T3_ftv=np.log1p(f.T3_ftv_ml))
    L = pd.DataFrame([json.loads(p.read_text()) for p in LN.glob("*.json")]).rename(columns={"pid": "patient_id"})
    f = f.merge(L[["patient_id"] + [c for c in TRAJ if c in L]], on="patient_id", how="left")
    lab = EN.read_labels().dropna(subset=["y", "subtype"])[["patient_id", "y", "subtype"]]
    fz = pd.read_csv(ROOT / "preds/ext_nact_scores.csv")[["patient_id", "ANCHOR_fused"]]
    d = lab.merge(f, on="patient_id").merge(fz, on="patient_id", how="left").merge(t2frame(LN), on="patient_id", how="left")
    d["y"] = d.y.astype(int)
    return d


def row(name, s, lam, d):
    y, c = d.y.values, s < lam
    fn, n1, n0 = int((c & (y == 1)).sum()), int((y == 1).sum()), int((y == 0).sum())
    lo, hi = clopper_pearson(fn, n1)
    sub = " | ".join(f"{int((c & (y == 1) & (d.subtype == g).values).sum())}/{int(((y == 1) & (d.subtype == g).values).sum())}" for g in SUBS)
    return f"| {name} | {fn}/{n1} = {fn / n1:.3f} ({lo:.3f}–{hi:.3f}) | {'held' if lo <= ALPHA else 'broken'} | {int((c & (y == 0)).sum())}/{n0} | {sub} |"


def main():
    if not LN.exists() or not any(LN.glob("*.json")):
        sys.exit("NACT four-visit features missing: run anchor.longitudinal --cohort nact first")
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "g7",
                                 "NACT-Pilot labels with v2 / v2-TN-guard", "G7 per reports/g7_preregistration.md"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id") \
        .merge(t2frame(ROOT / "data/derived/long/features"), on="patient_id", how="left")
    tr, cal = d2[d2.split == "train"].reset_index(drop=True), d2[d2.split == "cal"].reset_index(drop=True)
    med = design(tr).median()
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000)).fit(
        design(tr, med).values, tr.y.values)
    sc = lambda d: m.predict_proba(design(d, med).values)[:, 1]  # noqa: E731
    ref = pd.read_csv(ROOT / "preds/ANCHOR_v2.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    chk = float(np.abs(sc(cal) - ref.score.reindex(cal.patient_id).values).max())
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    y_cal = cal.y.values
    s_cal_v2 = sc(cal)
    s_cal_g = np.where(cal.subtype == "TN", fz.score.reindex(cal.patient_id).values, s_cal_v2)
    lam_v2, lam_g = crc_threshold(s_cal_v2[y_cal == 1], ALPHA), crc_threshold(s_cal_g[y_cal == 1], ALPHA)
    lam_fz = crc_threshold(fz.score.reindex(cal.patient_id).values[y_cal == 1], ALPHA)
    dn = nact_frame()
    s_v2 = sc(dn)
    s_g = np.where(dn.subtype == "TN", dn.ANCHOR_fused.values, s_v2)
    n_t1, n_t2 = int(dn.pch1_ftv_ml.notna().sum()), int(dn.pch2_ftv_ml.notna().sum())
    L = ["# G7: ANCHOR v2 and v2-TN-guard on NACT-Pilot", "", "Pre-registration: [g7_preregistration.md](g7_preregistration.md). "
         f"v2 refit check vs preds/ANCHOR_v2.csv (cal): {chk:.1e}. NACT-Pilot: {len(dn)} labelled ({int(dn.y.sum())} residual); "
         f"T1 features for {n_t1}, T2 for {n_t2}. Thresholds from I-SPY 2 cal, α = {ALPHA}.", "",
         "## Primary: misses on NACT-Pilot", "",
         "| Score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared | " + " | ".join(f"{g} missed" for g in SUBS) + " |",
         "|---|---|---|---|" + "---|" * len(SUBS),
         row("frozen ANCHOR (fused)", dn.ANCHOR_fused.values, lam_fz, dn), row("ANCHOR v2", s_v2, lam_v2, dn),
         row("v2-TN-guard", s_g, lam_g, dn)]
    hv, hg = halves(s_cal_v2, y_cal), halves(s_cal_g, y_cal)
    L += ["", "## Cost of the guard (I-SPY 2 cal halves)", "",
          f"v2: mean FNR {hv[0]:.3f}, {100 * hv[1]:.0f}% of pCR cleared; v2-TN-guard: {hg[0]:.3f}, {100 * hg[1]:.0f}%.", ""]
    e1 = pd.read_csv(ROOT / "preds/ANCHOR_v2_ext_ispy1.csv")[["patient_id", "y", "subtype", "score"]].merge(
        pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "ANCHOR_fused"]], on="patient_id")
    e1["y"] = e1.y.astype(int)
    s1_g = np.where(e1.subtype == "TN", e1.ANCHOR_fused.values, e1.score.values)
    L += ["## I-SPY 1 (descriptive: the guard was motivated here)", "",
          "| Score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared | " + " | ".join(f"{g} missed" for g in SUBS) + " |",
          "|---|---|---|---|" + "---|" * len(SUBS), row("ANCHOR v2", e1.score.values, lam_v2, e1), row("v2-TN-guard", s1_g, lam_g, e1), ""]
    (tr_s, cal_s, dn_s) = add_s2((tr, cal, dn), tr)
    L += [f"## Staged rule on NACT-Pilot (δ = {DELTA}, T3 score = v2)", ""] + STAGED_HEAD + [
        staged_row("NACT-Pilot", cal_s.assign(fused=s_cal_v2), dn_s.assign(fused=s_v2))]
    (ROOT / "reports/g7_nact_v2.md").write_text("\n".join(L) + "\n")
    dn.assign(score=s_v2, score_tn_guard=s_g)[["patient_id", "y", "subtype", "score", "score_tn_guard"]].to_csv(
        ROOT / "preds/ANCHOR_v2_ext_nact.csv", index=False)
    print("\n".join(L))


if __name__ == "__main__":
    main()
