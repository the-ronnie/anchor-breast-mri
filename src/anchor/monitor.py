"""Post-deployment monitoring (FUTURE-AI Traceability 3-4): anytime-valid miss-rate monitor and score / input drift checks.

`eprocess_alarm` is the Beta-mixture e-process of scripts/a1_monitoring.py (H0: miss rate <= alpha; alarm when E >= 1/delta; P(false alarm ever) <= delta however often it is checked).
`psi` is the population stability index used for score and input drift. Both are dependency-light (numpy / scipy)."""
from __future__ import annotations

import numpy as np
from scipy import special


def log_e(k, n, alpha=0.10):
    """log of the Beta-mixture e-value after n residual-disease cases with k misses (uniform prior on the miss rate in [alpha, 1])."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    num = special.betaln(k + 1, n - k + 1) + np.log(special.betaincc(k + 1, n - k + 1, alpha)) - np.log(1 - alpha)
    return num - (k * np.log(alpha) + (n - k) * np.log(1 - alpha))


def eprocess_alarm(misses, alpha=0.10, delta=0.05):
    """misses: 0/1 per residual-disease patient in arrival order (1 = the rule had cleared them). Returns (alarm_index or 0, final log E)."""
    x = np.asarray(misses, int)
    if len(x) == 0:
        return 0, 0.0
    k, n = np.cumsum(x), np.arange(1, len(x) + 1)
    le = log_e(k, n, alpha)
    hit = le >= np.log(1 / delta)
    return (int(np.argmax(hit) + 1) if hit.any() else 0), float(le[-1])


def psi(reference, current, bins=10, eps=1e-4):
    """Population stability index between two samples (bins from the reference deciles). Rule of thumb: < 0.1 stable, 0.1-0.25 moderate shift, > 0.25 large shift."""
    ref, cur = np.asarray(reference, float), np.asarray(current, float)
    ref, cur = ref[np.isfinite(ref)], cur[np.isfinite(cur)]
    if len(ref) < bins or len(cur) == 0:
        return float("nan")
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(ref, edges)[0] / len(ref) + eps
    c = np.histogram(cur, edges)[0] / len(cur) + eps
    return float(np.sum((c - r) * np.log(c / r)))
