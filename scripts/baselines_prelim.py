"""Preliminary baselines (Tier 1 head start) that need no images.

B0  clinical only, all eligible patients (865)
B1  FTV, using the published Li et al. 2020 features (384-patient subset)
B2  multi-feature logistic on the same published features

Protocol: frozen split v1. Models are tuned/assessed with 5-fold CV inside
`train` (out-of-fold scores), then refit on all of `train` and scored on `cal`.
The `test` split is NOT used here. Positive class y = 1 = residual disease.
Outputs: preds/prelim_<id>.csv (train OOF + cal) and reports/prelim_baselines.md
"""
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

split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
split = split[split.split.isin(["train", "cal"])]          # test stays untouched
cl = pd.read_excel(ROOT / "data/clinical/ISPY2-Imaging-Cohort-1-Clinical-Data.xlsx")
mf = pd.read_excel(ROOT / "data/clinical/Multi-feature-MRI-NACT-Data.xlsx").rename(
    columns={"CLINICAL-TRIAL-SUBJECT-ID": "patient_id"})
df = split.merge(cl.rename(columns={"Patient_ID": "patient_id"}), on="patient_id")
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]


def design(d, cols, onehot=()):
    X = d[list(cols)].astype(float).copy()
    for c in onehot:
        X = X.join(pd.get_dummies(d[c].astype(str), prefix=c, drop_first=True).astype(float))
    return X.fillna(X.median())


def fit_eval(name, d, X):
    """5-fold OOF on train (fold ids from the frozen split), refit, score cal."""
    tr, ca = d.split == "train", d.split == "cal"
    oof = np.full(tr.sum(), np.nan)
    Xtr, ytr, ftr = X[tr].values, d.y[tr].values, d.cv_fold[tr].values
    mk = lambda: make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
    for k in range(5):
        m = mk().fit(Xtr[ftr != k], ytr[ftr != k])
        oof[ftr == k] = m.predict_proba(Xtr[ftr == k])[:, 1]
    m = mk().fit(Xtr, ytr)
    pcal = m.predict_proba(X[ca].values)[:, 1]
    out = pd.concat([
        pd.DataFrame({"patient_id": d.patient_id[tr], "split": "train", "fold": ftr, "y": ytr, "score": oof,
                      "subtype": d.subtype[tr]}),
        pd.DataFrame({"patient_id": d.patient_id[ca], "split": "cal", "fold": -1, "y": d.y[ca], "score": pcal,
                      "subtype": d.subtype[ca]})])
    P.write(out, ROOT / f"preds/prelim_{name}.csv")
    r = {"model": name, "n_train": int(tr.sum()), "n_cal": int(ca.sum())}
    r["oof_auc"], r["oof_lo"], r["oof_hi"] = bootstrap_ci(ytr, oof, n_boot=2000)
    r["cal_auc"], r["cal_lo"], r["cal_hi"] = bootstrap_ci(d.y[ca].values, pcal, n_boot=2000)
    sub = {}
    for s in SUBS:
        msk = d.subtype[tr].values == s
        if len(np.unique(ytr[msk])) == 2:
            sub[s] = roc_auc_score(ytr[msk], oof[msk])
    r["oof_auc_by_subtype"] = sub
    return r


def uni_auc(d, col):
    """Direction-free single-feature AUC on train+cal (descriptive)."""
    a = roc_auc_score(d.y, d[col].astype(float).fillna(d[col].median()))
    return max(a, 1 - a)


rows = []
# ---- B0: clinical only (all eligible) ----
df["age"] = df.Age_at_Screening
rows.append(fit_eval("B0a_subtype_age", df, design(df, ["age"], onehot=["subtype"])))
rows.append(fit_eval("B0b_subtype_age_mp_arm", df, design(df, ["age", "MP"], onehot=["subtype", "Arm"])))

# ---- B1/B2: published features (subset) ----
d = df.merge(mf, on="patient_id")
for c in ["VOLUME_TUM_BLU_V10", "VOLUME_TUM_BLU_V40"]:
    d["log_" + c] = np.log1p(d[c])
desc = {c: uni_auc(d, c) for c in ["FTV_pch_T0_T3", "VOLUME_TUM_BLU_V40", "log_VOLUME_TUM_BLU_V40",
                                    "LD_T3", "LD_pch_T0_T3", "FTV_pch_T0_T2", "BPE_pch_T0_T3", "SPHERICITY_T3"]}
desc_sub = {s: {c: uni_auc(d[d.subtype == s], c) for c in ["FTV_pch_T0_T3", "log_VOLUME_TUM_BLU_V40", "LD_T3"]}
            for s in SUBS if d[d.subtype == s].y.nunique() == 2}
rows.append(fit_eval("B1a_ftv_T3", d, design(d, ["log_VOLUME_TUM_BLU_V40"])))
rows.append(fit_eval("B1b_ftv_T3_pch", d, design(d, ["log_VOLUME_TUM_BLU_V40", "FTV_pch_T0_T3"])))
rows.append(fit_eval("B1c_ftv_T3_pch_subtype", d, design(d, ["log_VOLUME_TUM_BLU_V40", "FTV_pch_T0_T3"], onehot=["subtype"])))
feat = ["log_VOLUME_TUM_BLU_V10", "log_VOLUME_TUM_BLU_V40", "SPHERICITY_T0", "SPHERICITY_T3", "LD_T0", "LD_T3",
        "BPE_5slice_mean_T0", "BPE_5slice_mean_T3", "FTV_pch_T0_T3", "LD_pch_T0_T3", "Sphericity_pch_T0_T3", "BPE_pch_T0_T3"]
rows.append(fit_eval("B2a_multifeature", d, design(d, feat)))
rows.append(fit_eval("B2b_multifeature_subtype", d, design(d, feat, onehot=["subtype"])))

# ---- report ----
fmt = lambda a, l, h: f"{a:.3f} ({l:.3f}–{h:.3f})"
lines = ["# Preliminary baselines (no images; test split untouched)", "",
         f"Frozen split v1. B0 uses all eligible train/cal patients; B1/B2 use the {len(d)} train/cal patients "
         "in the published Li et al. 2020 feature sheet. Positive class = residual disease.", "",
         "| Model | n train / cal | Train 5-fold OOF AUROC (95% CI) | Cal AUROC (95% CI) | OOF AUROC by subtype |",
         "|---|---|---|---|---|"]
for r in rows:
    subs = ", ".join(f"{k} {v:.2f}" for k, v in r["oof_auc_by_subtype"].items())
    lines.append(f"| {r['model']} | {r['n_train']} / {r['n_cal']} | {fmt(r['oof_auc'], r['oof_lo'], r['oof_hi'])} | "
                 f"{fmt(r['cal_auc'], r['cal_lo'], r['cal_hi'])} | {subs} |")
lines += ["", "## Single published features (train + cal, direction-free AUROC)", "",
          "| Feature | AUROC |", "|---|---|"] + [f"| {k} | {v:.3f} |" for k, v in desc.items()]
lines += ["", "## Single features by subtype", "", "| Subtype | " + " | ".join(next(iter(desc_sub.values())).keys()) + " |",
          "|---|---|---|---|"] + [f"| {s} | " + " | ".join(f"{v:.3f}" for v in dd.values()) + " |" for s, dd in desc_sub.items()]
(ROOT / "reports/prelim_baselines.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
