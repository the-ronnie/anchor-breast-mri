"""C3b: label-free feature harmonisation (ComBat-style location / scale) before the certified rule-out.

Batches: scanner vendor inside I-SPY 2 (GE / Siemens / Philips); I-SPY 1 and NACT-Pilot as one batch each.
For each continuous feature: pooled OLS feature ~ subtype (+ batch) on all patients (no labels), then remove the
batch location shift and rescale each batch's residual SD to the pooled SD (ComBat without empirical-Bayes
shrinkage; subtype effects are preserved). The target batch's own unlabelled patients are used, as a new site could.
Evaluations (α = 0.10), each with and without harmonisation:
  (a) leave-one-vendor-out inside I-SPY 2 (as in E3);
  (b) I-SPY 2 → I-SPY 1 and I-SPY 2 → NACT-Pilot (models fit on I-SPY 2 train, CRC on I-SPY 2 cal).
Output: reports/c3b_harmonisation.md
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
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import e3_internal_external as E3  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402

FEATS = sorted(set(E3.B2 + E3.BED))
SUBS = ("HR+/HER2-", "HR-/HER2+", "TN")


def harmonise(d, batch):
    """Return a copy of d with FEATS harmonised across `batch` (array of batch labels)."""
    d = d.copy()
    S = np.column_stack([np.ones(len(d))] + [(d.subtype == s).astype(float).values for s in SUBS])
    for c in FEATS:
        x = d[c].astype(float).replace([np.inf, -np.inf], np.nan).values
        ok = np.isfinite(x)
        beta, *_ = np.linalg.lstsq(S[ok], x[ok], rcond=None)
        resid = x - S @ beta
        sd_pool = np.nanstd(resid[ok])
        out = x.copy()
        for b in np.unique(batch):
            m = (batch == b) & ok
            if m.sum() < 5:
                continue
            mu, sd = resid[m].mean(), resid[m].std() + 1e-9
            out[batch == b] = S[batch == b] @ beta + (resid[batch == b] - mu) / sd * sd_pool
        d[c] = out
    return d


def fit_eval(tr, cal, tgt, cols, sub):
    med = E3.design(tr, cols, sub).median()
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
    m.fit(E3.design(tr, cols, sub, med).values, tr.y.values)
    s_cal = m.predict_proba(E3.design(cal, cols, sub, med).values)[:, 1]
    s_t = m.predict_proba(E3.design(tgt, cols, sub, med).values)[:, 1]
    lam = crc_threshold(s_cal[cal.y.values == 1], E3.ALPHA)
    y = tgt.y.values.astype(int)
    cl = s_t < lam
    fn, n1 = int((cl & (y == 1)).sum()), int((y == 1).sum())
    return {"auroc": roc_auc_score(y, s_t), "fn": fn, "npos": n1, "fnr": fn / n1, "ci": clopper_pearson(fn, n1),
            "yield": (cl & (y == 0)).sum() / max((y == 0).sum(), 1)}


def external(name):
    f = pd.read_csv(ROOT / f"data/{name}/features_table.csv") if (ROOT / f"data/{name}/features_table.csv").exists() else \
        pd.DataFrame([json.loads(p.read_text()) for p in (ROOT / f"data/{name}/features").glob("*.json")])
    f = f.rename(columns={"pid": "patient_id"})
    f["patient_id"] = f.patient_id.astype(str)
    lab = pd.read_csv(ROOT / ("preds/ext_ispy1_scores.csv" if name == "derived_ispy1" else "preds/ext_nact_scores.csv"))
    d = lab[["patient_id", "y", "subtype"]].merge(f, on="patient_id")
    d["log_T0_ftv"], d["log_T3_ftv"] = np.log1p(d.T0_ftv_ml), np.log1p(d.T3_ftv_ml)
    return d


def main():
    d2 = E3.load()
    L = ["# C3b: label-free ComBat-style harmonisation before the rule-out (α = 0.10)", "",
         "Each cell: missed / residual = FNR (95% CI); % of pCR cleared. 'raw' = no harmonisation, 'harm.' = harmonised "
         "(batches = vendor inside I-SPY 2; the external cohort is its own batch). No labels are used for harmonisation.", "",
         "| Target | Model | raw | harm. |", "|---|---|---|---|"]
    fmt = lambda r: f"{r['fn']}/{r['npos']} = {r['fnr']:.3f} ({r['ci'][0]:.2f}–{r['ci'][1]:.2f}); {100 * r['yield']:.0f}%"  # noqa: E731
    for v in ("GE", "Siemens", "Philips"):
        held = (d2.vendor == v).values
        dh = harmonise(d2, d2.vendor.fillna("other").values)
        for name, (cols, sub) in E3.MODELS.items():
            res = []
            for dd in (d2, dh):
                src, tgt = dd[~held], dd[held]
                res.append(fit_eval(src[src.split == "train"], src[src.split == "cal"], tgt, cols, sub))
            L.append(f"| held-out vendor {v} | {name} | {fmt(res[0])} | {fmt(res[1])} |")
    for ext, label in (("derived_ispy1", "I-SPY 1"), ("derived_nact", "NACT-Pilot")):
        de = external(ext)
        both = pd.concat([d2.assign(_b=d2.vendor.fillna("other")), de.assign(_b=label, split="ext")], ignore_index=True)
        bh = harmonise(both, both._b.values)
        for name, (cols, sub) in E3.MODELS.items():
            res = []
            for dd in (both, bh):
                res.append(fit_eval(dd[dd.split == "train"], dd[dd.split == "cal"], dd[dd.split == "ext"], cols, sub))
            L.append(f"| {label} | {name} | {fmt(res[0])} | {fmt(res[1])} |")
    (ROOT / "reports/c3b_harmonisation.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
