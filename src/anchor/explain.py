"""Local and global explanations for the tabular head of ANCHOR (ANCHOR-tab-core, a standardised logistic regression).

For a logistic model the log-odds are an exact sum of per-feature contributions: logit = intercept + sum_j coef_j * (x_j - mean_j) / scale_j.
`contributions` returns that decomposition for one patient (local explanation); the coefficients themselves are the global explanation.
The CNN half of ANCHOR is explained separately (occlusion maps, reports/x5b_summary.md); the stacker gives the tabular logit a weight of 0.868 and the CNN logit 0.267.
"""
from __future__ import annotations

import numpy as np


def contributions(x, feature_names, mean_, scale_, coef_, intercept_=0.0, fill=None):
    """Per-feature contributions (log-odds) for one patient. x: raw feature values (NaN allowed; `fill` = training medians used for imputation).
    Returns (list of (name, value, contribution) sorted by |contribution| descending, intercept, total logit)."""
    x = np.asarray(x, float).copy()
    if fill is not None:
        nan = ~np.isfinite(x)
        x[nan] = np.asarray(fill, float)[nan]
    z = (x - np.asarray(mean_, float)) / np.asarray(scale_, float)
    c = np.asarray(coef_, float) * z
    order = np.argsort(-np.abs(c))
    return [(feature_names[i], float(x[i]), float(c[i])) for i in order], float(intercept_), float(intercept_ + c.sum())


def plain_language(contribs, top=3):
    """One short sentence per leading feature: raises or lowers the estimated chance that cancer remains."""
    out = []
    for name, val, c in contribs[:top]:
        out.append(f"{name} = {val:.3g}: {'raises' if c > 0 else 'lowers'} the estimated chance of remaining cancer ({c:+.2f} log-odds)")
    return out


# Clinician-facing groups of the 15 tab-core inputs (+ subtype indicators). Correlated features trade off against each other from refit to refit,
# so the group total is the stable unit of explanation (reports/y4_explainability.md, section 4b).
GROUPS = {
    "Residual enhancement in the tumour bed": ["bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "T3_ftv_frac_inside_bed"],
    "Tumour size before surgery": ["log_T3_ftv", "T3_ftv_ld_mm"],
    "Tumour size before chemotherapy": ["log_T0_ftv", "T0_ftv_ld_mm"],
    "Change with chemotherapy": ["pch_ftv_ml", "pch_ftv_ld_mm"],
    "Enhancement pattern in the bed": ["bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean", "bed_T3_washout"],
    "Tumour shape": ["T0_ftv_sphericity", "T3_ftv_sphericity"],
    "Tumour type (receptors)": ["sub_HR+/HER2-", "sub_HR-/HER2+", "sub_TN"],
}


def group_contributions(contribs, groups=GROUPS):
    """Sum the per-feature contributions of `contribs` (output of `contributions`) within each clinician-facing group, sorted by |total|."""
    by = {n: c for n, _, c in contribs}
    tot = {g: float(sum(by.get(n, 0.0) for n in names)) for g, names in groups.items()}
    return sorted(tot.items(), key=lambda kv: -abs(kv[1]))
