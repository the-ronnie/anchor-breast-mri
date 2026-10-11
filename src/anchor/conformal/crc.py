"""Certified rule-out thresholds for residual disease (N1).

Convention: score s = calibrated P(residual disease). A patient is *cleared*
(residual disease excluded) when s < lambda. Only residual-disease patients
(y = 1) enter the calibration, so the bound is on the false-negative rate
FNR = P(cleared | residual disease).
"""
from __future__ import annotations

import numpy as np
from scipy.stats import binom


def crc_threshold(scores_pos, alpha: float) -> float:
    """Conformal risk control (Angelopoulos et al., ICLR 2024).

    Largest lambda with (n1 * FNR_hat(lambda) + 1) / (n1 + 1) <= alpha, which
    gives E[FNR] <= alpha on a new exchangeable patient. Returns 0.0 (clear
    nobody) when n1 is too small (n1 < 1/alpha - 1).
    """
    s = np.sort(np.asarray(scores_pos, dtype=float))
    n1 = len(s)
    k = int(np.floor(alpha * (n1 + 1) - 1))  # positives allowed strictly below lambda
    if k < 0:
        return 0.0
    if k >= n1:
        return 1.0 + 1e-12
    return float(s[k])


def np_umbrella_threshold(scores_pos, alpha: float, delta: float) -> float:
    """High-probability version (Neyman-Pearson umbrella, Tong et al. 2018).

    Chooses lambda = k-th smallest positive score with the largest k such that
    P(FNR > alpha) <= delta, i.e. Binom(n1, alpha).cdf(k - 1) <= delta.
    Needs n1 >= log(delta) / log(1 - alpha) (59 for alpha = delta = 0.05).
    """
    s = np.sort(np.asarray(scores_pos, dtype=float))
    n1 = len(s)
    ks = np.arange(1, n1 + 1)
    ok = binom.cdf(ks - 1, n1, alpha) <= delta
    if not ok.any():
        return 0.0
    k = int(ks[ok].max())
    return float(s[k - 1])


def mondrian_thresholds(scores, y, groups, alpha: float, method: str = "crc", delta: float = 0.05,
                        min_pos: int = 40) -> dict:
    """Per-group thresholds (e.g. per molecular subtype). Groups with fewer
    than `min_pos` residual-disease patients get the pooled threshold."""
    scores, y, groups = map(np.asarray, (scores, y, groups))
    fit = (lambda sp: crc_threshold(sp, alpha)) if method == "crc" else \
          (lambda sp: np_umbrella_threshold(sp, alpha, delta))
    pooled = fit(scores[y == 1])
    out = {"__pooled__": pooled}
    for g in np.unique(groups):
        sp = scores[(groups == g) & (y == 1)]
        out[g] = fit(sp) if len(sp) >= min_pos else pooled
    return out


def apply_threshold(scores, lam, groups=None) -> np.ndarray:
    """Return a boolean array: True = cleared (residual disease excluded)."""
    scores = np.asarray(scores, dtype=float)
    if isinstance(lam, dict):
        groups = np.asarray(groups)
        lams = np.array([lam.get(g, lam["__pooled__"]) for g in groups])
        return scores < lams
    return scores < lam


def rule_out_metrics(cleared, y) -> dict:
    """Yield and safety of a clearing rule. y = 1 means residual disease."""
    cleared, y = np.asarray(cleared, bool), np.asarray(y, int)
    n, n_pos, n_neg = len(y), int((y == 1).sum()), int((y == 0).sum())
    fn = int((cleared & (y == 1)).sum())
    tn = int((cleared & (y == 0)).sum())
    return {
        "n": n,
        "cleared": int(cleared.sum()),
        "yield_all": cleared.mean() if n else np.nan,          # share of all patients cleared
        "yield_pcr": tn / n_neg if n_neg else np.nan,           # share of pCR patients cleared
        "fnr": fn / n_pos if n_pos else np.nan,                 # missed residual disease
        "fn": fn,
        "npv": tn / cleared.sum() if cleared.sum() else np.nan,
    }
