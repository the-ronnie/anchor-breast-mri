"""A8 (#6): three-way decision (clear / defer / surgery) with joint high-probability guarantees (Learn-then-Test).

Rule for a new patient with fused score s and ensemble disagreement u (SD of the per-seed fused scores):
    clear if s < lam and u < tau;  defer if s < lam and u >= tau;  otherwise surgery.
Two risks, controlled jointly with probability >= 1 - delta over the calibration draw:
    R1 = P(cleared | residual disease) <= alpha        (miss rate)
    R2 = P(deferred)                    <= beta        (deferral budget)
Learn-then-Test (Angelopoulos et al. 2021): for every (lam, tau) on a grid, exact binomial p-values for
H0: R1 > alpha and H0: R2 > beta; a configuration is certified if both are rejected. Family-wise error control by
fixed-sequence testing along lam (increasing, per tau) with a Bonferroni split over tau values. Among certified
configurations, the one with the highest calibration yield (% pCR cleared) is used.
Reference without deferral: tau = inf (the Neyman-Pearson-style high-probability threshold on s alone).
Calibration: I-SPY 2 cal; evaluation: I-SPY 2 test and I-SPY 1 (per-seed scores from the frozen weights).
Output: reports/a8_three_way.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import c6_deferral_signals as C6  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402

ALPHA, DELTA = 0.10, 0.10


def pval_gt(k, n, r):
    """p-value for H0: true rate > r given k events out of n (small k is evidence against H0)."""
    return binom.cdf(k, n, r)


def certify(cal, beta, taus):
    s, u, y = cal.fused.values, cal.seed_sd.values, cal.y.values.astype(int)
    lams = np.unique(np.quantile(s, np.linspace(0.01, 0.8, 80)))
    best = None
    d_tau = DELTA / len(taus)  # Bonferroni over tau; fixed sequence along lam inside each tau
    for tau in taus:
        for lam in lams:  # increasing lam = more clearing = riskier; stop at the first failure
            clear = (s < lam) & (u < tau)
            defer = (s < lam) & (u >= tau)
            p1 = pval_gt(int((clear & (y == 1)).sum()), int((y == 1).sum()), ALPHA)
            p2 = pval_gt(int(defer.sum()), len(y), beta) if beta < 1 else 0.0
            if max(p1, p2) > d_tau:
                break
            yld = (clear & (y == 0)).sum() / (y == 0).sum()
            if best is None or yld > best[2]:
                best = (lam, tau, yld)
    return best


def evaluate(d, lam, tau):
    s, u, y = d.fused.values, d.seed_sd.values, d.y.values.astype(int)
    clear, defer = (s < lam) & (u < tau), (s < lam) & (u >= tau)
    fn, npos = int((clear & (y == 1)).sum()), int((y == 1).sum())
    return {"fnr": fn / npos, "fn": fn, "npos": npos, "ci": clopper_pearson(fn, npos),
            "yield": (clear & (y == 0)).sum() / (y == 0).sum(), "defer": defer.mean(),
            "defer_res": int((defer & (y == 1)).sum())}


def main():
    fr = C6.cohort_frames(C6.stacker())
    i2, i1 = fr["I-SPY 2 cal + test"], fr["I-SPY 1"]
    cal, te = i2[i2.split == "cal"], i2[i2.split == "test"]
    taus = list(np.quantile(cal.seed_sd, [0.5, 0.7, 0.8, 0.9])) + [np.inf]
    L = ["# A8: three-way decision with joint high-probability guarantees (Learn-then-Test)", "",
         f"Clear if fused score < λ and seed SD < τ; defer if score < λ and seed SD ≥ τ; else surgery. Certified on I-SPY 2 cal "
         f"(n = {len(cal)}): miss rate ≤ {ALPHA} and deferral rate ≤ β, each with probability ≥ 1 − δ (δ = {DELTA}, jointly, "
         "fixed-sequence over λ × Bonferroni over τ). β = 'none' is the high-probability rule without deferral (τ = ∞).", "",
         "| Deferral budget β | λ | τ (seed SD) | Cal % pCR cleared | Test: FNR (95% CI) | Test % pCR cleared | Test deferred (residual among them) | I-SPY 1: FNR (95% CI) | I-SPY 1 % pCR cleared | I-SPY 1 deferred |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for beta in (1.0, 0.05, 0.10, 0.20):
        b = certify(cal, beta, [np.inf] if beta == 1.0 else taus)
        if b is None:
            L.append(f"| {beta} | – | – | nothing certified | | | | | | |"); continue
        lam, tau, yc = b
        t, e = evaluate(te, lam, tau), evaluate(i1, lam, tau)
        L.append(f"| {'none' if beta == 1.0 else f'{beta:.2f}'} | {lam:.3f} | {'∞' if np.isinf(tau) else f'{tau:.3f}'} | {100 * yc:.0f}% | "
                 f"{t['fn']}/{t['npos']} = {t['fnr']:.3f} ({t['ci'][0]:.2f}–{t['ci'][1]:.2f}) | {100 * t['yield']:.0f}% | "
                 f"{100 * t['defer']:.0f}% ({t['defer_res']}) | {e['fn']}/{e['npos']} = {e['fnr']:.3f} ({e['ci'][0]:.2f}–{e['ci'][1]:.2f}) | "
                 f"{100 * e['yield']:.0f}% | {100 * e['defer']:.0f}% |")
    (ROOT / "reports/a8_three_way.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
