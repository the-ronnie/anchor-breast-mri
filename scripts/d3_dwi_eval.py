"""D3: does ADC (diffusion MRI) add to ANCHOR on the ACRIN-6698 subset? Laptop analysis of data/derived/dwi_features.csv.

Subset: I-SPY 2 cohort patients with an ADC map + manual tumour ROI at T3 (ACRIN-6698 only). Because the subset is
small and spans train / cal / test, models are compared by repeated stratified 5-fold CV over the whole subset
(20 repeats): logistic regression on (a) logit of the frozen ANCHOR-tab-core score + subtype, (b) (a) + ADC features.
The frozen score is out-of-fold for train patients and from the train-refit model for cal / test, so it never saw
the patient. Certified yield: CRC (alpha = 0.10) on random halves of the pooled out-of-fold scores.
Output: reports/d3_dwi.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402

ADC = ["dwi_T3_adc_mean", "dwi_T3_adc_p10", "dwi_T3_adc_low_frac", "dwi_T3_roi_ml", "dwi_pch_T3_adc_mean", "dwi_T0_adc_mean"]


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def oof(X, y, rep):
    out = np.zeros(len(y))
    for fit, te in StratifiedKFold(5, shuffle=True, random_state=rep).split(X, y):
        m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
        out[te] = m.fit(X[fit], y[fit]).predict_proba(X[te])[:, 1]
    return out


def certified(s, y, sub, rng, n=200):
    r = []
    for _ in range(n):
        idx = rng.permutation(len(y)); h = len(y) // 2
        a, b = idx[:h], idx[h:]
        c = s[b] < crc_threshold(s[a][y[a] == 1], 0.10)
        tn = sub[b] == "TN"
        r.append(((c & (y[b] == 1)).sum() / max((y[b] == 1).sum(), 1), (c & (y[b] == 0)).sum() / max((y[b] == 0).sum(), 1),
                  (c & tn & (y[b] == 0)).sum() / max((tn & (y[b] == 0)).sum(), 1)))
    return np.array(r).mean(0)


def main():
    dw = pd.read_csv(ROOT / "data/derived/dwi_features.csv")
    fz = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv")[["patient_id", "y", "subtype", "split", "score"]]
    d = fz.merge(dw, on="patient_id").dropna(subset=["dwi_T3_adc_mean"]).reset_index(drop=True)
    y, sub = d.y.values.astype(int), d.subtype.values
    base = np.c_[logit(d.score.values), pd.get_dummies(d.subtype, drop_first=True).astype(float).values]
    adc = d[ADC].astype(float)
    adc = adc.fillna(adc.median()).values
    single = {c: roc_auc_score(y, d[c].fillna(d[c].median())) for c in ADC}
    L = ["# D3: ADC (diffusion MRI) on top of ANCHOR-tab-core, ACRIN-6698 subset", "",
         f"Subset: {len(d)} patients with T3 ADC + manual ROI ({int(y.sum())} residual, {int((y == 0).sum())} pCR; "
         f"TN {int((sub == 'TN').sum())}). Splits: {d.split.value_counts().to_dict()}.", "",
         "Single-feature AUROC for residual disease (direction-free): " + ", ".join(f"{k} {max(v, 1 - v):.3f}" for k, v in single.items()) + ".", "",
         "| Model (20 × 5-fold CV over the subset) | AUROC (mean ± sd over repeats) | TN AUROC | Certified FNR | % pCR cleared | TN: % pCR cleared |",
         "|---|---|---|---|---|---|"]
    rng = np.random.default_rng(0)
    for name, X in (("frozen ANCHOR-tab-core score + subtype", base), ("+ ADC features", np.c_[base, adc])):
        au, au_tn, cert = [], [], []
        for rep in range(20):
            s = oof(X, y, rep)
            au.append(roc_auc_score(y, s)); au_tn.append(roc_auc_score(y[sub == "TN"], s[sub == "TN"]))
            cert.append(certified(s, y, sub, rng, n=50))
        cert = np.mean(cert, 0)
        L.append(f"| {name} | {np.mean(au):.3f} ± {np.std(au):.3f} | {np.mean(au_tn):.3f} | {cert[0]:.3f} | {100 * cert[1]:.0f}% | {100 * cert[2]:.0f}% |")
    (ROOT / "reports/d3_dwi.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
