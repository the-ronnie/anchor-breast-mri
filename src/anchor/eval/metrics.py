"""Evaluation utilities (runbook D5): AUROC with patient-level bootstrap CIs,
DeLong test for paired AUROCs, Clopper-Pearson intervals, calibration."""
from __future__ import annotations

import numpy as np
from scipy import stats
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


def bootstrap_ci(y, s, metric=roc_auc_score, n_boot: int = 2000, seed: int = 0, level: float = 0.95):
    """Point estimate + percentile CI from patient-level resampling."""
    y, s = np.asarray(y), np.asarray(s)
    rng = np.random.default_rng(seed)
    est = metric(y, s)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if len(np.unique(y[idx])) < 2:
            continue
        vals.append(metric(y[idx], s[idx]))
    lo, hi = np.percentile(vals, [(1 - level) / 2 * 100, (1 + level) / 2 * 100])
    return float(est), float(lo), float(hi)


def _midrank(x):
    order = np.argsort(x)
    xs = x[order]
    n = len(x)
    t = np.zeros(n)
    i = 0
    while i < n:
        j = i
        while j < n and xs[j] == xs[i]:
            j += 1
        t[i:j] = 0.5 * (i + j - 1) + 1
        i = j
    out = np.empty(n)
    out[order] = t
    return out


def delong_test(y, s1, s2):
    """Two-sided DeLong test for two correlated AUROCs (fast algorithm,
    Sun & Xu 2014). Returns (auc1, auc2, z, p)."""
    y = np.asarray(y).astype(int)
    preds = np.vstack([np.asarray(s1, float), np.asarray(s2, float)])
    pos, neg = preds[:, y == 1], preds[:, y == 0]
    m, n = pos.shape[1], neg.shape[1]
    tx = np.array([_midrank(p) for p in pos])
    ty = np.array([_midrank(q) for q in neg])
    tz = np.array([_midrank(np.concatenate([p, q])) for p, q in zip(pos, neg)])
    aucs = (tz[:, :m].sum(axis=1) / m - (m + 1) / 2) / n
    v01 = (tz[:, :m] - tx) / n
    v10 = 1 - (tz[:, m:] - ty) / m
    cov = np.cov(v01) / m + np.cov(v10) / n
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    z = (aucs[0] - aucs[1]) / np.sqrt(var) if var > 0 else 0.0
    p = 2 * stats.norm.sf(abs(z))
    return float(aucs[0]), float(aucs[1]), float(z), float(p)


def clopper_pearson(k: int, n: int, level: float = 0.95):
    """Exact binomial CI for k events out of n."""
    a = 1 - level
    lo = stats.beta.ppf(a / 2, k, n - k + 1) if k > 0 else 0.0
    hi = stats.beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0
    return float(lo), float(hi)


def calibration_slope_intercept(y, p, eps: float = 1e-6):
    """Logistic recalibration: logit(P(y=1)) = a + b * logit(p)."""
    p = np.clip(np.asarray(p, float), eps, 1 - eps)
    lp = np.log(p / (1 - p))
    try:
        import statsmodels.api as sm
    except ImportError:  # same maximum-likelihood fit without statsmodels
        from sklearn.linear_model import LogisticRegression
        fit = LogisticRegression(penalty=None, max_iter=1000).fit(lp[:, None], np.asarray(y))
        return {"intercept": float(fit.intercept_[0]), "slope": float(fit.coef_[0, 0])}
    fit = sm.GLM(np.asarray(y), sm.add_constant(lp), family=sm.families.Binomial()).fit()
    return {"intercept": float(fit.params[0]), "slope": float(fit.params[1])}


def summary(y, p, n_boot: int = 2000, seed: int = 0) -> dict:
    """Discrimination + calibration summary for one model."""
    auc, lo, hi = bootstrap_ci(y, p, roc_auc_score, n_boot, seed)
    ap, aplo, aphi = bootstrap_ci(y, p, average_precision_score, n_boot, seed)
    return {"auroc": auc, "auroc_ci": [lo, hi], "auprc": ap, "auprc_ci": [aplo, aphi],
            "brier": float(brier_score_loss(y, p))}
