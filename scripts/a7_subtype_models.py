"""A7 (#4): subtype-aware models for the rule-out (misses concentrate in TN and HER2+).

Variants (all fit on I-SPY 2 train, one pooled CRC threshold at alpha = 0.10 from I-SPY 2 cal):
  pooled        ANCHOR-tab-core recipe (subtype as main effects only) - reference
  interactions  pooled features + feature x TN and feature x HER2+ terms (L2 logistic, CV-chosen C)
  separate      one logistic model per group (HR+/HER2-, HER2+ = HR+/HER2+ and HR-/HER2+, TN); scores pooled
Per-subtype FNR / % pCR cleared on 200 re-splits of cal + test (threshold from one half), plus one-shot test, I-SPY 1
and NACT. Output: reports/a7_subtype_models.md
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
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import c3b_harmonisation as H  # noqa: E402
import e3_internal_external as E3  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402

GROUPS = {"HR+/HER2-": ["HR+/HER2-"], "HER2+": ["HR+/HER2+", "HR-/HER2+"], "TN": ["TN"]}
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]


def lr():
    return make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))


def X_pooled(d, med):
    return E3.design(d, E3.CORE, True, med)


def X_inter(d, med):
    X = X_pooled(d, med)
    tn = (d.subtype == "TN").astype(float).values[:, None]
    her2 = d.subtype.isin(GROUPS["HER2+"]).astype(float).values[:, None]
    base = X[E3.CORE].values
    return np.c_[X.values, base * tn, base * her2]


def fit(variant, tr):
    med = E3.design(tr, E3.CORE, True).median()
    if variant == "pooled":
        m = lr().fit(X_pooled(tr, med).values, tr.y.values)
        return lambda d: m.predict_proba(X_pooled(d, med).values)[:, 1]
    if variant == "interactions":
        m = lr().fit(X_inter(tr, med), tr.y.values)
        return lambda d: m.predict_proba(X_inter(d, med))[:, 1]
    models = {}
    for g, subs in GROUPS.items():
        t = tr[tr.subtype.isin(subs)]
        models[g] = lr().fit(E3.design(t, E3.CORE, False, med).values, t.y.values)

    def score(d):
        s = np.full(len(d), np.nan)
        for g, subs in GROUPS.items():
            m_ = d.subtype.isin(subs).values
            if m_.any():
                s[m_] = models[g].predict_proba(E3.design(d[m_], E3.CORE, False, med).values)[:, 1]
        return s
    return score


def per_sub(cl, d):
    y, sub = d.y.values.astype(int), d.subtype.values
    out = {}
    for g in ["All", "TN", "HER2+", "HR+/HER2-"]:
        m = np.ones(len(d), bool) if g == "All" else np.isin(sub, GROUPS[g])
        pos, neg = m & (y == 1), m & (y == 0)
        out[g] = ((cl & pos).sum() / max(pos.sum(), 1), (cl & neg).sum() / max(neg.sum(), 1), int((cl & pos).sum()), int(pos.sum()))
    return out


def main():
    d2 = E3.load()
    tr, cal, te = (d2[d2.split == s] for s in ("train", "cal", "test"))
    e1, en = H.external("derived_ispy1"), H.external("derived_nact")
    pool = pd.concat([cal, te], ignore_index=True)
    L = ["# A7: subtype-aware models (one pooled CRC threshold, α = 0.10)", "",
         "Re-split cells: mean FNR / mean % of pCR cleared over 200 random halves of cal + test. One-shot cells: missed / residual; % pCR cleared.", "",
         "| Model | Cal AUROC | Re-splits: All | TN | HER2+ | HR+/HER2- | Test: All | I-SPY 1: All | I-SPY 1: TN + HER2+ | NACT missed |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for v in ("pooled", "interactions", "separate"):
        sc = fit(v, tr)
        s_pool, s_cal = sc(pool), sc(cal)
        rng = np.random.default_rng(0); acc = {}
        for _ in range(200):
            idx = rng.permutation(len(pool)); h = len(pool) // 2
            a, b = idx[:h], idx[h:]
            lam = crc_threshold(s_pool[a][pool.y.values[a] == 1], 0.10)
            for g, val in per_sub(s_pool[b] < lam, pool.iloc[b]).items():
                acc.setdefault(g, []).append(val[:2])
        lam = crc_threshold(s_cal[cal.y.values == 1], 0.10)
        one = {k: per_sub(sc(dd) < lam, dd) for k, dd in (("test", te), ("ispy1", e1), ("nact", en))}
        cell = lambda g: f"{np.mean([x[0] for x in acc[g]]):.3f} / {100 * np.mean([x[1] for x in acc[g]]):.0f}%"  # noqa: E731
        i1 = one["ispy1"]
        hi_fn = i1["TN"][2] + i1["HER2+"][2]; hi_n = i1["TN"][3] + i1["HER2+"][3]
        L.append(f"| {v} | {roc_auc_score(cal.y, s_cal):.3f} | {cell('All')} | {cell('TN')} | {cell('HER2+')} | {cell('HR+/HER2-')} | "
                 f"{one['test']['All'][2]}/{one['test']['All'][3]}; {100 * one['test']['All'][1]:.0f}% | "
                 f"{i1['All'][2]}/{i1['All'][3]}; {100 * i1['All'][1]:.0f}% | {hi_fn}/{hi_n} | {one['nact']['All'][2]}/{one['nact']['All'][3]} |")
    (ROOT / "reports/a7_subtype_models.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
