"""C6 (#5): which label-free signals catch the residual cancers that ANCHOR clears?

Among patients cleared by ANCHOR (fused) at alpha = 0.10 (frozen I-SPY 2 cal threshold), defer the top q of the
cleared patients ranked by a label-free signal and count missed residual cases removed vs pCR patients lost.
Signals:
  seed_sd        SD of the fused score across the 5 Siamese seeds (ensemble disagreement)
  ood            Mahalanobis distance of the ANCHOR-tab-core inputs from the I-SPY 2 training distribution
  reg_fail       1 - warped-VOI Dice (registration QC, C1)
  scatter        share of T3 enhancing tissue lying outside the tumour bed, times log(1 + #components) (B2 pattern)
  near_threshold how close the fused score is to the threshold (lambda - score)^-1
Random deferral of the same number of patients removes q x (misses) on average.
Cohorts: I-SPY 2 cal + test (seeds available), I-SPY 1, NACT-Pilot. Output: reports/c6_deferral_signals.md
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402

CORE = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity", "pch_ftv_ml",
        "pch_ftv_ld_mm", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95",
        "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]
Q = (0.1, 0.2, 0.3)


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def stacker():
    """The frozen fused stacker, refit exactly as in tier3_analysis.fuse (deterministic), without writing files."""
    tab = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv").set_index("patient_id")
    deep = pd.read_csv(ROOT / "preds/anchor.csv").set_index("patient_id")
    d = tab[["split", "y"]].join(tab.score.rename("t")).join(deep.score.rename("s"), how="inner").dropna()
    tr = d.split == "train"
    return LogisticRegression().fit(np.c_[logit(d.t[tr]), logit(d.s[tr])], d.y[tr])


def feats(cohort):
    p = ROOT / "data" / cohort / "features_table.csv"
    f = pd.read_csv(p) if p.exists() else pd.DataFrame([json.loads(x.read_text()) for x in (ROOT / "data" / cohort / "features").glob("*.json")])
    f = f.rename(columns={"pid": "patient_id"})
    f["patient_id"] = f.patient_id.astype(str)
    f["log_T0_ftv"], f["log_T3_ftv"] = np.log1p(f.T0_ftv_ml), np.log1p(f.T3_ftv_ml)
    return f


def cohort_frames(st):
    """Per cohort: patient_id, y, fused score, per-seed fused scores, features."""
    out = {}
    tab = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    seeds = pd.read_csv(ROOT / "preds/anchor_seeds.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    i2 = tab[tab.split.isin(["cal", "test"])][["patient_id", "y", "score", "split"]].merge(seeds, on="patient_id")
    out["I-SPY 2 cal + test"] = (i2.rename(columns={"score": "tab"}), feats("derived"))
    for name, f_scores, f_deep, cohort in (("I-SPY 1", "ext_ispy1_scores", "anchor_ext_ispy1", "derived_ispy1"),
                                           ("NACT-Pilot", "ext_nact_scores", "anchor_ext_nact", "derived_nact")):
        e = pd.read_csv(ROOT / f"preds/{f_scores}.csv")[["patient_id", "y", "ANCHOR_tab_core"]].rename(columns={"ANCHOR_tab_core": "tab"})
        dp = pd.read_csv(ROOT / f"preds/{f_deep}.csv")
        out[name] = (e.merge(dp, on="patient_id").assign(patient_id=lambda x: x.patient_id.astype(str)), feats(cohort))
    for k, (d, f) in out.items():
        sc = [c for c in d.columns if c.startswith("seed")]
        per = np.column_stack([st.predict_proba(np.c_[logit(d.tab), logit(d[c])])[:, 1] for c in sc])
        d["fused"] = st.predict_proba(np.c_[logit(d.tab), logit(d[sc].mean(1))])[:, 1]
        d["seed_sd"] = per.std(1)
        out[k] = d.merge(f, on="patient_id", how="left")
    return out


def main():
    st = stacker()
    fr = cohort_frames(st)
    tab = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv")
    cal = tab[tab.split == "cal"]
    lam = crc_threshold(cal.score[cal.y == 1].values, 0.10)
    ref = feats("derived").merge(pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str)), on="patient_id")
    R = ref[ref.split == "train"][CORE].astype(float).replace([np.inf, -np.inf], np.nan)
    mu, med = R.mean(), R.median()
    Z = ((R.fillna(med) - mu) / (R.std() + 1e-9)).values
    icov = np.linalg.pinv(np.cov(Z.T))
    L = ["# C6: label-free signals for deferring cleared patients (ANCHOR fused, α = 0.10)", "",
         f"Fused threshold λ = {lam:.3f} (I-SPY 2 cal). Among cleared patients, the top q by each signal are deferred to "
         "standard work-up. Cells: missed residual cases removed / pCR patients lost. 'random' = expected under random deferral.", ""]
    for name, d in fr.items():
        cl = d[d.fused < lam].copy()
        nfn = int(cl.y.sum()); ncl = len(cl)
        X = ((cl[CORE].astype(float).replace([np.inf, -np.inf], np.nan).fillna(med) - mu) / (R.std() + 1e-9)).values
        cl["ood"] = np.sqrt(np.einsum("ij,jk,ik->i", X, icov, X))
        cl["reg_fail"] = 1 - cl.reg_qc_voi_dice.fillna(0)
        cl["scatter"] = (1 - cl.T3_ftv_frac_inside_bed.fillna(1)) * np.log1p(cl.T3_ftv_ncomp.fillna(0))
        cl["near_threshold"] = cl.fused - lam  # closest to the threshold first (least negative)
        L += [f"## {name}: {ncl} cleared, of whom {nfn} have residual disease", "",
              "| Signal | " + " | ".join(f"q = {int(100 * q)}%" for q in Q) + " |", "|---|" + "---|" * len(Q)]
        for sig in ("seed_sd", "ood", "reg_fail", "scatter", "near_threshold"):
            cells = []
            for q in Q:
                k = int(np.ceil(q * ncl))
                top = cl.sort_values(sig, ascending=False).head(k)
                cells.append(f"{int(top.y.sum())} / {int((top.y == 0).sum())}")
            L.append(f"| {sig} | " + " | ".join(cells) + " |")
        L.append("| random (expected) | " + " | ".join(f"{q * nfn:.1f} / {q * (ncl - nfn):.1f}" for q in Q) + " |")
        L.append("")
    (ROOT / "reports/c6_deferral_signals.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
