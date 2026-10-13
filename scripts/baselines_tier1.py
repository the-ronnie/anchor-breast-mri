"""Tier 1 baselines B0-B2 on our own features for all eligible patients.

Reads data/derived/features/*.json (pipeline output), the frozen split and the
clinical sheet. Each model: 5-fold OOF on train (frozen folds), refit on all of
train, score cal AND test. Test scores are written to preds/ but only
scripts/evaluate_test.py may evaluate them (at a gate).

Also validates our FTV against the published Li et al. 2020 sheet (overlap).
Outputs: preds/B*.csv, reports/tier1_baselines.md, data/derived/features_table.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.eval.metrics import bootstrap_ci  # noqa: E402
from anchor.io import preds as P  # noqa: E402

DER = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "derived"
feats = pd.DataFrame([json.loads(p.read_text()) for p in sorted((DER / "features").glob("*.json"))])
feats.to_csv(DER / "features_table.csv", index=False)
split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
cl = pd.read_excel(ROOT / "data/clinical/ISPY2-Imaging-Cohort-1-Clinical-Data.xlsx").rename(columns={"Patient_ID": "patient_id"})
df = split.merge(cl, on="patient_id").merge(feats.rename(columns={"pid": "patient_id"}), on="patient_id", how="left")
have = df.T0_ftv_ml.notna()
print(f"features available for {have.sum()}/{len(df)} patients")
df = df[have].copy()
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]

# --- validate FTV against published sheet
mf = pd.read_excel(ROOT / "data/clinical/Multi-feature-MRI-NACT-Data.xlsx").rename(columns={"CLINICAL-TRIAL-SUBJECT-ID": "patient_id"})
v = df.merge(mf, on="patient_id")
val = {"n_overlap": len(v)}
if len(v):
    for ours, pub in (("T0_ftv_ml", "VOLUME_TUM_BLU_V10"), ("T3_ftv_ml", "VOLUME_TUM_BLU_V40")):
        val[f"{ours}_vs_pub_spearman"] = float(v[ours].corr(v[pub], method="spearman"))
        val[f"{ours}_median_abs_diff_cc"] = float((v[ours] - v[pub]).abs().median())


def design(d, cols, onehot=()):
    X = d[list(cols)].astype(float).copy()
    X = X.replace([np.inf, -np.inf], np.nan)
    for c in onehot:
        X = X.join(pd.get_dummies(d[c].astype(str), prefix=c, drop_first=True).astype(float))
    return X.fillna(X[d.split == "train"].median())


def fit(name, d, X):
    tr = (d.split == "train").values
    mk = lambda: make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))  # noqa: E731
    Xtr, ytr, ftr = X[tr].values, d.y[tr].values, d.cv_fold[tr].values
    oof = np.full(tr.sum(), np.nan)
    for k in range(5):
        oof[ftr == k] = mk().fit(Xtr[ftr != k], ytr[ftr != k]).predict_proba(Xtr[ftr == k])[:, 1]
    m = mk().fit(Xtr, ytr)
    other = ~tr
    pr = m.predict_proba(X[other].values)[:, 1]
    out = pd.concat([
        pd.DataFrame({"patient_id": d.patient_id[tr], "split": "train", "fold": ftr, "y": ytr, "score": oof, "subtype": d.subtype[tr]}),
        pd.DataFrame({"patient_id": d.patient_id[other], "split": d.split[other], "fold": -1, "y": d.y[other], "score": pr,
                      "subtype": d.subtype[other]})])
    P.write(out, ROOT / f"preds/{name}.csv")
    ca = (d.split == "cal").values
    r = {"model": name, "n_train": int(tr.sum()), "n_cal": int(ca.sum())}
    r["oof"] = bootstrap_ci(ytr, oof)
    r["cal"] = bootstrap_ci(d.y[ca].values, m.predict_proba(X[ca].values)[:, 1])
    r["oof_sub"] = {s: roc_auc_score(ytr[d.subtype[tr].values == s], oof[d.subtype[tr].values == s])
                    for s in SUBS if len(set(ytr[d.subtype[tr].values == s])) == 2}
    return r


df["age"] = df.Age_at_Screening
df["log_T0_ftv"], df["log_T3_ftv"] = np.log1p(df.T0_ftv_ml), np.log1p(df.T3_ftv_ml)
rows = [
    fit("B0_clinical", df, design(df, ["age", "MP"], onehot=["subtype", "Arm"])),
    fit("B1_ftv_T3", df, design(df, ["log_T3_ftv"])),
    fit("B1_ftv_T3_pch", df, design(df, ["log_T3_ftv", "pch_ftv_ml"])),
    fit("B2_multifeature", df, design(df, ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity",
                                           "T3_ftv_sphericity", "T0_bpe_mean", "T3_bpe_mean", "pch_ftv_ml", "pch_ftv_ld_mm"])),
    fit("B2_multifeature_subtype", df, design(df, ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity",
                                                   "T3_ftv_sphericity", "T0_bpe_mean", "T3_bpe_mean", "pch_ftv_ml", "pch_ftv_ld_mm"],
                                                  onehot=["subtype"])),
]
# B3 radiomics (L1 logistic over radiomics-lite features + subtype), if available
rad_path = DER / "radiomics.csv"
if rad_path.exists():
    rad = pd.read_csv(rad_path).rename(columns={"pid": "patient_id"})
    dr = df.merge(rad, on="patient_id", how="left")
    rcols = [c for c in rad.columns if c.startswith("rad_") and dr[c].notna().mean() > 0.8]
    from sklearn.linear_model import LogisticRegressionCV as LRCV
    def fit_l1(name, d, X):
        global LogisticRegressionCV
        keep = LogisticRegressionCV
        LogisticRegressionCV = lambda **k: LRCV(Cs=10, cv=4, penalty="l1", solver="saga", scoring="neg_log_loss", max_iter=5000)  # noqa: E731
        try:
            return fit(name, d, X)
        finally:
            LogisticRegressionCV = keep
    rows.append(fit_l1("B3_radiomics", dr, design(dr, rcols, onehot=["subtype"])))

# B4 original pitch: nnU-Net segmentation of T3 (+ T0) volume + clinical
if "nn_T3_ml" in df:
    df["log_nn_T3"], df["log_nn_T0"] = np.log1p(df.nn_T3_ml), np.log1p(df.nn_T0_ml)
    rows.append(fit("B4_nnunet_T3", df, design(df, ["log_nn_T3", "log_nn_T0", "age"], onehot=["subtype"])))

# ANCHOR-tabular: B2 features + tumour-bed features (N2, no deep model yet)
bed_cols = ["bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_enh_frac", "bed_T3_pe_mean", "bed_T3_pe_p95",
            "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]
b2_cols = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity",
           "T0_bpe_mean", "T3_bpe_mean", "pch_ftv_ml", "pch_ftv_ld_mm"]
if all(c in df for c in bed_cols):
    rows.append(fit("ANCHOR_tab_bed", df, design(df, b2_cols + bed_cols, onehot=["subtype"])))
    # Transportable variant (pre-specified before the I-SPY 1 unlock): drops features whose definition depends on
    # cohort-specific breast / background masks (BPE proxy, bed enhancement fraction vs breast-tissue percentile).
    core = [c for c in b2_cols + bed_cols if c not in ("T0_bpe_mean", "T3_bpe_mean", "bed_T3_enh_frac")]
    rows.append(fit("ANCHOR_tab_core", df, design(df, core, onehot=["subtype"])))

# N3 segmentation-shift summary (train + cal only: uses pCR labels)
if "nn_T0_dice_vs_expert" in df:
    d3 = df[df.split != "test"]
    shift = ["", "## Segmentation shift (N3), MAMA-MIA nnU-Net, out-of-fold models, train + cal", "",
             "| Group | n | T0 Dice vs expert (median) | T0 Dice vs UCSF FTV | T3 Dice vs UCSF FTV | T3 non-empty | T3 predicted mL (median) |",
             "|---|---|---|---|---|---|---|"]
    for gname, g in [("all", d3), ("pCR", d3[d3.pcr == 1]), ("residual", d3[d3.pcr == 0])] + \
                    [(s, d3[d3.subtype == s]) for s in SUBS]:
        shift.append(f"| {gname} | {len(g)} | {g.nn_T0_dice_vs_expert.median():.3f} | {g.nn_T0_dice_vs_ftv.median():.3f} | "
                     f"{g.nn_T3_dice_vs_ftv.median():.3f} | {(g.nn_T3_ml > 0.1).mean():.2f} | {g.nn_T3_ml.median():.2f} |")
else:
    shift = []

uni = {c: (lambda a: max(a, 1 - a))(roc_auc_score(df.y[df.split != "test"], df[c][df.split != "test"].fillna(df[c].median())))
       for c in ["T3_ftv_ml", "pch_ftv_ml", "T3_ftv_ld_mm", "pch_ftv_ld_mm", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv",
                 "bed_T3_enh_frac", "nn_T3_ml"] if c in df}
fmt = lambda t: f"{t[0]:.3f} ({t[1]:.3f}–{t[2]:.3f})"  # noqa: E731
L = ["# Tier 1 baselines (our features; test split untouched)", "", f"Patients with features: {len(df)}", "",
     "FTV validation vs published sheet: " + ", ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in val.items()), "",
     "| Model | n train / cal | Train OOF AUROC (95% CI) | Cal AUROC (95% CI) | OOF by subtype |", "|---|---|---|---|---|"]
L += [f"| {r['model']} | {r['n_train']} / {r['n_cal']} | {fmt(r['oof'])} | {fmt(r['cal'])} | "
      + ", ".join(f"{k} {v:.2f}" for k, v in r["oof_sub"].items()) + " |" for r in rows]
L += ["", "## Single features (train + cal, direction-free AUROC)", "", "| Feature | AUROC |", "|---|---|"] + [f"| {k} | {v:.3f} |" for k, v in uni.items()]
L += shift
(ROOT / "reports/tier1_baselines.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
