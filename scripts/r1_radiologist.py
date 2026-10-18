"""R1: ANCHOR vs the radiologist's MRI assessment (current practice) on I-SPY 1.

I-SPY 1 records the radiologist-measured MRI longest diameter (LD, mm; spans invasive + DCIS) at all four visits
(baseline, 1-3 d after AC start, inter-regimen, pre-surgery). In practice, a radiologic complete response (rCR:
pre-surgery LD = 0) is read as "probably pCR". I-SPY 2 public data has baseline LD only, so this is I-SPY 1 only
(labels unlocked in Tier 4; descriptive comparison, logged as gate "r1_radiologist").

  1. Rules: rCR vs ANCHOR (fused / v2) at the certified threshold (CRC alpha = 0.10, I-SPY 2 cal), and the
     combinations "both clear" / "either clears"; misses, % pCR cleared, NPV, RCB II-III among misses.
  2. ANCHOR at the radiologist's yield: the ANCHOR threshold that clears as many pCR patients as rCR (chosen on
     outcomes, so descriptive) and its misses; exact McNemar on residual-disease patients.
  3. Discrimination (AUROC, bootstrap CI; DeLong vs ANCHOR fused) of radiologist LD / LD change vs ANCHOR and the
     automated LD / FTV.
  4. Mid-treatment: radiologist LD change at T1 / T2 vs the automated FTV / LD change (four-visit features).
  5. Agreement of automated (largest FTV component) LD with the radiologist LD per visit (Spearman).
Outputs: reports/r1_radiologist.md
"""
import csv
import datetime as dt
import getpass
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, spearmanr
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson, delong_test  # noqa: E402

LOCKED = ROOT / "data/locked/I-SPY-1-All-Patient-Clinical-and-Outcome-Data.xlsx"
VIS = {"T0": "MRI LD Baseline", "T1": "MRI LD 1-3dAC", "T2": "MRI LD InterReg", "T3": "MRI LD PreSurg"}


def lam_of(pred):
    c = pd.read_csv(ROOT / f"preds/{pred}.csv").query("split == 'cal'")
    return crc_threshold(c.score[c.y == 1].values, 0.10)


def load():
    c = pd.read_excel(LOCKED, sheet_name="TCIA Patient Clinical Subset")
    o = pd.read_excel(LOCKED, sheet_name="TCIA Outcomes Subset")[["SUBJECTID", "RCBClass"]]
    c = c.merge(o, on="SUBJECTID").assign(patient_id=lambda x: "ISPY1_" + x.SUBJECTID.astype(int).astype(str))
    c = c.rename(columns={v: f"rad_{k}" for k, v in VIS.items()})
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "ANCHOR_fused"]]
    v2 = pd.read_csv(ROOT / "preds/ANCHOR_v2_ext_ispy1.csv")[["patient_id", "score"]].rename(columns={"score": "ANCHOR_v2"})
    L = pd.DataFrame([json.loads(p.read_text()) for p in (ROOT / "data/derived_ispy1/long/features").glob("*.json")])
    keep = ["pid"] + [f"{t}_ftv_lcc_ld_mm" for t in VIS] + [f"{t}_ftv_ml" for t in VIS] + ["pch1_ftv_ml", "pch2_ftv_ml"]
    L = L[[k for k in keep if k in L]].rename(columns={"pid": "patient_id"})
    d = e.merge(v2, on="patient_id").merge(c[["patient_id", "RCBClass"] + [f"rad_{k}" for k in VIS]], on="patient_id", how="left")
    d = d.merge(L, on="patient_id", how="left")
    d["y"] = d.y.astype(int)
    for t in ("T1", "T2", "T3"):
        d[f"rad_pch_{t}"] = 100 * (d[f"rad_{t}"] - d.rad_T0) / d.rad_T0
        d[f"auto_ldpch_{t}"] = 100 * (d[f"{t}_ftv_lcc_ld_mm"] - d.T0_ftv_lcc_ld_mm) / d.T0_ftv_lcc_ld_mm.replace(0, np.nan)
    return d


def rule_row(name, cl, d):
    y = d.y.values; cl = np.asarray(cl, bool)
    fn, n1, tn, n0 = int((cl & (y == 1)).sum()), int((y == 1).sum()), int((cl & (y == 0)).sum()), int((y == 0).sum())
    lo, hi = clopper_pearson(fn, n1)
    hi_rcb = int((cl & (y == 1) & d.RCBClass.isin([2, 3]).values).sum())
    npv = tn / max(tn + fn, 1)
    return (f"| {name} | {int(cl.sum())} | {fn}/{n1} = {fn / n1:.3f} ({lo:.3f}–{hi:.3f}) | {tn}/{n0} = {100 * tn / n0:.0f}% | "
            f"{npv:.2f} | {hi_rcb} |")


def mcnemar(a, b, y):
    """Exact McNemar on residual-disease patients: cleared by a only vs by b only."""
    pos = y == 1
    n10, n01 = int((a & ~b & pos).sum()), int((~a & b & pos).sum())
    p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
    return n10, n01, p


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "r1_radiologist",
                                 "I-SPY 1 labels + radiologist MRI LD (clinical sheet)", "R1: ANCHOR vs radiologic complete response"])
    d = load()
    d = d[d.rad_T3.notna()].reset_index(drop=True)
    y = d.y.values
    lf, lv = lam_of("ANCHOR_fused"), lam_of("ANCHOR_v2")
    rcr = (d.rad_T3 == 0).values
    af, av = (d.ANCHOR_fused < lf).values, (d.ANCHOR_v2 < lv).values
    L = ["# R1: ANCHOR vs the radiologist's MRI assessment (I-SPY 1)", "",
         f"{len(d)} labelled I-SPY 1 patients with a radiologist pre-surgery LD ({int((y == 1).sum())} residual, {int((y == 0).sum())} pCR). "
         "rCR = radiologic complete response (pre-surgery LD = 0 mm). ANCHOR thresholds: CRC α = 0.10 on I-SPY 2 cal (frozen). "
         "Labels were unlocked in Tier 4; this is a descriptive comparison (logged).", "",
         "## 1. Clearing rules", "",
         "| Rule | Cleared | Missed / residual = FNR (95% CI) | pCR cleared | NPV | Misses with RCB II–III |", "|---|---|---|---|---|---|"]
    rules = {"Radiologist: rCR (LD = 0)": rcr, "ANCHOR (fused), certified": af, "ANCHOR v2, certified": av,
             "rCR and ANCHOR (fused) both clear": rcr & af, "rCR or ANCHOR (fused) clears": rcr | af}
    for k, v in rules.items():
        L.append(rule_row(k, v, d))
    n_pcr_rcr = int((rcr & (y == 0)).sum())
    # ANCHOR threshold matched to the radiologist's pCR yield (outcome-chosen; descriptive)
    s0 = np.sort(d.ANCHOR_fused.values[y == 0])
    lm = (s0[n_pcr_rcr - 1] + s0[n_pcr_rcr]) / 2 if 0 < n_pcr_rcr < len(s0) else s0[0]
    am = (d.ANCHOR_fused < lm).values
    L += ["", "## 2. ANCHOR at the radiologist's yield", "",
          f"Threshold chosen on I-SPY 1 outcomes so that ANCHOR (fused) clears the same number of pCR patients as rCR ({n_pcr_rcr}) "
          f"(λ = {lm:.3f}; certified λ = {lf:.3f}). Descriptive only.", "",
          "| Rule | Cleared | Missed / residual = FNR (95% CI) | pCR cleared | NPV | Misses with RCB II–III |", "|---|---|---|---|---|---|",
          rule_row("Radiologist: rCR", rcr, d), rule_row("ANCHOR (fused), yield-matched", am, d)]
    for name, a in (("ANCHOR yield-matched", am), ("ANCHOR certified", af)):
        n10, n01, p = mcnemar(rcr, a, y)
        L.append(f"\nResidual-disease patients cleared by rCR only: {n10}; by {name} only: {n01}; exact McNemar p = {p:.3f}.")
    agree = pd.crosstab(pd.Series(rcr, name="rCR"), pd.Series(af, name="ANCHOR certified"))
    L += ["", "Overlap of the two clearing rules (all patients):", "", "| | ANCHOR does not clear | ANCHOR clears |", "|---|---|---|"]
    for r, lab in ((False, "rCR no"), (True, "rCR yes")):
        L.append(f"| {lab} | {agree.loc[r].get(False, 0) if r in agree.index else 0} | {agree.loc[r].get(True, 0) if r in agree.index else 0} |")
    # discrimination
    L += ["", "## 3. Discrimination (residual disease vs pCR)", "",
          "| Score | n | AUROC (95% CI) | DeLong p vs ANCHOR (fused) |", "|---|---|---|---|"]
    scores = {"ANCHOR (fused)": "ANCHOR_fused", "ANCHOR v2": "ANCHOR_v2", "Radiologist pre-surgery LD": "rad_T3",
              "Radiologist LD change T0→T3 (%)": "rad_pch_T3", "Automated pre-surgery LD (largest FTV component)": "T3_ftv_lcc_ld_mm",
              "Automated pre-surgery FTV": "T3_ftv_ml"}
    for k, c in scores.items():
        m = d[c].notna().values & np.isfinite(d[c].values.astype(float))
        b = bootstrap_ci(y[m], d[c].values[m].astype(float))
        p = "" if c == "ANCHOR_fused" else f"{delong_test(y[m], d.ANCHOR_fused.values[m], d[c].values[m].astype(float))[3]:.3f}"
        L.append(f"| {k} | {int(m.sum())} | {b[0]:.3f} ({b[1]:.2f}–{b[2]:.2f}) | {p} |")
    # mid-treatment
    L += ["", "## 4. Mid-treatment response: radiologist vs automated", "",
          "| Visit | Radiologist LD change AUROC (n) | Automated LD change AUROC | Automated FTV change AUROC |", "|---|---|---|---|"]
    for t, ftv in (("T1", "pch1_ftv_ml"), ("T2", "pch2_ftv_ml")):
        cells = []
        for c in (f"rad_pch_{t}", f"auto_ldpch_{t}", ftv):
            m = np.isfinite(d[c].values.astype(float))
            cells.append(f"{roc_auc_score(y[m], d[c].values[m]):.3f} ({int(m.sum())})")
        L.append(f"| {t} | " + " | ".join(cells) + " |")
    # agreement
    L += ["", "## 5. Automated vs radiologist LD", "", "| Visit | n | Spearman ρ | Median radiologist LD (mm) | Median automated LD (mm) |",
          "|---|---|---|---|---|"]
    for t in VIS:
        m = d[f"rad_{t}"].notna() & d[f"{t}_ftv_lcc_ld_mm"].notna()
        r = spearmanr(d.loc[m, f"rad_{t}"], d.loc[m, f"{t}_ftv_lcc_ld_mm"]).statistic
        L.append(f"| {t} | {int(m.sum())} | {r:.2f} | {d.loc[m, f'rad_{t}'].median():.0f} | {d.loc[m, f'{t}_ftv_lcc_ld_mm'].median():.0f} |")
    # where the radiologist and ANCHOR disagree on residual-disease patients
    sub = d[(y == 1) & (rcr | af)]
    L += ["", "## 6. Residual-disease patients cleared by either rule", "",
          "| Patient | Subtype | RCB | rCR | ANCHOR clears | Radiologist LD T0 → T3 (mm) | Automated FTV T3 (mL) |", "|---|---|---|---|---|---|---|"]
    for r in sub.itertuples():
        L.append(f"| {r.patient_id} | {r.subtype} | {'' if pd.isna(r.RCBClass) else int(r.RCBClass)} | {'yes' if r.rad_T3 == 0 else ''} | "
                 f"{'yes' if r.ANCHOR_fused < lf else ''} | {r.rad_T0:.0f} → {r.rad_T3:.0f} | {r.T3_ftv_ml:.2f} |")
    (ROOT / "reports/r1_radiologist.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
