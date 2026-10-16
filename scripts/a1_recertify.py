"""A1: local recertification under shift - how many labelled local patients does a new hospital need?

I-SPY 1 (112 labelled patients) plays the new hospital. For m labelled local patients (random draws), the
rule-out threshold is re-fitted and the realised miss rate (FNR) and % of pCR patients cleared are measured on the
remaining I-SPY 1 patients. Scores are the frozen models' I-SPY 1 scores (preds/ext_ispy1_scores.csv) and I-SPY 2
cal scores (preds/<model>.csv); nothing is refitted except the threshold.

Strategies (alpha = target FNR):
  ispy2      I-SPY 2 cal threshold as is (no local data)                         [m-independent]
  weighted   I-SPY 2 cal positives re-weighted by a domain classifier trained on *unlabelled* I-SPY 1 features
             (weighted CRC, per-test-patient threshold; Tibshirani et al. 2019 style)  [m-independent]
  weighted_core  the same with a domain classifier on the transportable features only (no BPE / enh. fraction)
  balanced   weighted CRC on I-SPY 2 cal + local with equal total weight (50 / 50) for the two cohorts
  local      CRC on the m local patients only
  pooled     CRC on I-SPY 2 cal + the m local patients
  mondrian   per-subtype CRC on the pooled set (pooled fallback when a subtype has < 15 positives)
  np_local   high-probability (Neyman-Pearson umbrella, delta = 0.10) threshold on the m local patients
Outputs: reports/a1_recertify.md, reports/a1_recertify.csv, reports/fig_a1_recertify.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import (apply_threshold, crc_threshold, mondrian_thresholds,  # noqa: E402
                                  np_umbrella_threshold)

MODELS = {"ANCHOR_fused": "ANCHOR (fused)", "ANCHOR_tab_core": "ANCHOR-tab-core",
          "ANCHOR_tab_bed": "ANCHOR-tab (with BPE)", "B2_multifeature_subtype": "B2 published-style (with BPE)",
          "B1_ftv_T3": "B1 FTV"}
MS = (10, 20, 30, 50, 75)
N_DRAWS = 1000
DELTA = 0.10
USEFUL = 0.25  # "useful" = clears at least a quarter of pCR patients
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
DOMAIN = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity",
          "T0_bpe_mean", "T3_bpe_mean", "pch_ftv_ml", "pch_ftv_ld_mm", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv",
          "bed_T3_enh_frac", "bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean", "bed_T3_washout",
          "T3_ftv_frac_inside_bed"]
CORE_DOMAIN = [c for c in DOMAIN if c not in ("T0_bpe_mean", "T3_bpe_mean", "bed_T3_enh_frac")]


# ------------------------------------------------------------------ weights
def domain_weights(cols=DOMAIN):
    """Density ratio p_target(x) / p_source(x) from a cross-fitted logistic domain classifier
    (source = I-SPY 2 cal, target = all I-SPY 1 patients, labels never used). Returns (w_source, w_target)."""
    f2 = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    src = sp[sp.split == "cal"][["patient_id", "subtype"]].merge(f2, on="patient_id")
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")
    f1 = pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"})
    tgt = ext[["patient_id", "subtype"]].merge(f1, on="patient_id", how="left")
    d = pd.concat([src.assign(dom=0), tgt.assign(dom=1)], ignore_index=True).copy()
    d["log_T0_ftv"], d["log_T3_ftv"] = np.log1p(d.T0_ftv_ml), np.log1p(d.T3_ftv_ml)
    X = d[list(cols)].astype(float).replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X[d.dom == 0].median())
    X = X.join(pd.get_dummies(d.subtype, prefix="sub").astype(float))
    p = np.zeros(len(d))
    for fit, out in StratifiedKFold(5, shuffle=True, random_state=0).split(X, d.dom):
        clf = make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=5000)).fit(X.iloc[fit], d.dom.iloc[fit])
        p[out] = clf.predict_proba(X.iloc[out])[:, 1]
    p = np.clip(p, 1e-3, 1 - 1e-3)
    w = p / (1 - p) * (d.dom == 0).sum() / (d.dom == 1).sum()
    w = np.clip(w, 0.05, 20.0)
    from sklearn.metrics import roc_auc_score
    auc = roc_auc_score(d.dom, p)
    ws = pd.Series(w[d.dom.values == 0], index=src.patient_id.values)
    wt = pd.Series(w[d.dom.values == 1], index=tgt.patient_id.values)
    return ws, wt, auc


def weighted_crc_threshold(s_pos, w_pos, w_test, alpha):
    """Weighted CRC (FNR loss in [0, 1]): for each test weight, the largest lambda (a positive score) with
    (sum_i w_i 1[s_i < lambda] + w_test) / (sum_i w_i + w_test) <= alpha. Clears nobody if none qualifies."""
    o = np.argsort(s_pos)
    s, w = np.asarray(s_pos)[o], np.asarray(w_pos)[o]
    cw = np.concatenate([[0.0], np.cumsum(w)])  # weight strictly below s[k] = cw[k]
    tot = w.sum()
    out = np.zeros(len(w_test))
    for j, wt in enumerate(np.asarray(w_test)):
        ok = np.where((cw[:-1] + wt) / (tot + wt) <= alpha)[0]
        out[j] = s[ok.max()] if len(ok) else 0.0
    return out


# ---------------------------------------------------------------- simulation
def evaluate(cleared, y):
    pos, neg = y == 1, y == 0
    return (cleared & pos).sum() / max(pos.sum(), 1), (cleared & neg).sum() / max(neg.sum(), 1), cleared.sum()


def run(model, alpha, W, rng):
    cal = pd.read_csv(ROOT / f"preds/{model}.csv")
    cal = cal[cal.split == "cal"].set_index("patient_id")
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv").dropna(subset=[model]).reset_index(drop=True)
    s_ext, y_ext, g_ext = ext[model].values, ext.y.values.astype(int), ext.subtype.values
    c_pos = cal.score[cal.y == 1]
    lam2 = crc_threshold(c_pos.values, alpha)
    lam_w = {k: weighted_crc_threshold(c_pos.values, ws.reindex(c_pos.index).values, wt.reindex(ext.patient_id).values, alpha)
             for k, (ws, wt, _) in W.items()}
    rows = []
    for m in (0,) + MS:
        for _ in range(N_DRAWS if m else 1):
            idx = rng.permutation(len(ext))
            loc, te = idx[:m], idx[m:]
            sl, yl, gl = s_ext[loc], y_ext[loc], g_ext[loc]
            st, yt, gt = s_ext[te], y_ext[te], g_ext[te]
            strat = {"ispy2": st < lam2, **{k: st < v[te] for k, v in lam_w.items()}}
            if m:
                strat["local"] = st < crc_threshold(sl[yl == 1], alpha)
                pooled_s = np.r_[cal.score.values, sl]
                pooled_y = np.r_[cal.y.values, yl]
                pooled_g = np.r_[cal.subtype.values, gl]
                strat["pooled"] = st < crc_threshold(pooled_s[pooled_y == 1], alpha)
                th = mondrian_thresholds(pooled_s, pooled_y, pooled_g, alpha, min_pos=15)
                strat["mondrian"] = apply_threshold(st, th, gt)
                strat["np_local"] = st < np_umbrella_threshold(sl[yl == 1], alpha, DELTA)
                lp = sl[yl == 1]  # balanced: each cohort carries half of the total calibration weight
                wb = np.r_[np.full(len(c_pos), 0.5 / len(cal)), np.full(len(lp), 0.5 / m)]
                strat["balanced"] = st < weighted_crc_threshold(np.r_[c_pos.values, lp], wb, [0.5 / m], alpha)[0]
            for k, cl in strat.items():
                fnr, ypcr, n = evaluate(cl, yt)
                rows.append({"model": model, "alpha": alpha, "m": m, "strategy": k, "fnr": fnr, "yield_pcr": ypcr,
                             "cleared": n})
    return pd.DataFrame(rows)


def main():
    rng = np.random.default_rng(2026)
    W = {"weighted": domain_weights(DOMAIN), "weighted_core": domain_weights(CORE_DOMAIN)}
    ess = {k: v[1].sum() ** 2 / (v[1] ** 2).sum() for k, v in W.items()}
    res = pd.concat([run(mod, a, W, rng) for mod in MODELS for a in (0.10, 0.05)], ignore_index=True)
    g = res.groupby(["model", "alpha", "strategy", "m"])
    summ = g.agg(mean_fnr=("fnr", "mean"), p_fnr_gt_alpha=("fnr", lambda x: np.nan), mean_yield_pcr=("yield_pcr", "mean"),
                 p_zero_cleared=("cleared", lambda x: (x == 0).mean()), draws=("fnr", "size")).reset_index()
    summ["p_fnr_gt_alpha"] = [(grp.fnr > a + 1e-12).mean() for (_, a, _, _), grp in g]
    summ.to_csv(ROOT / "reports/a1_recertify.csv", index=False)

    L = ["# A1: local recertification on I-SPY 1 (post hoc transfer analysis)", "",
         "I-SPY 1 (n = 112; 82 residual, 30 pCR) is treated as a new hospital. For m labelled local patients "
         f"({N_DRAWS} random draws per m), the rule-out threshold is re-fitted and evaluated on the remaining I-SPY 1 "
         "patients. Model scores are the frozen ones (no model refitting). Note: I-SPY 1 labels were already unlocked "
         "in Tier 4, so this is a transfer analysis, not a fresh external test.", "",
         "Domain classifiers (I-SPY 2 cal vs I-SPY 1, unlabelled features, cross-fitted logistic regression): "
         f"all features incl. BPE AUROC {W['weighted'][2]:.3f} (weight ESS {ess['weighted']:.0f} / 112); "
         f"transportable features only AUROC {W['weighted_core'][2]:.3f} (ESS {ess['weighted_core']:.0f} / 112).", ""]
    nice = {"ispy2": "I-SPY 2 threshold", "weighted": "weighted CRC, all features (no labels)",
            "weighted_core": "weighted CRC, transportable features (no labels)", "local": "local CRC",
            "pooled": "pooled CRC", "balanced": "balanced 50/50 CRC", "mondrian": "Mondrian (pooled)",
            "np_local": f"NP local (δ = {DELTA})"}
    for a in (0.10, 0.05):
        L += [f"## α = {a:.2f}", "", "Each cell: mean realised FNR / P(FNR > α) / mean % of pCR cleared.", ""]
        for mod, label in MODELS.items():
            L += [f"### {label}", "", "| Strategy | " + " | ".join(f"m = {m}" for m in (0,) + MS) + " |",
                  "|---|" + "---|" * (len(MS) + 1)]
            for k, kn in nice.items():
                cells = []
                for m in (0,) + MS:
                    r = summ[(summ.model == mod) & (summ.alpha == a) & (summ.strategy == k) & (summ.m == m)]
                    cells.append("–" if not len(r) else
                                 f"{r.mean_fnr.iloc[0]:.3f} / {r.p_fnr_gt_alpha.iloc[0]:.2f} / {100 * r.mean_yield_pcr.iloc[0]:.0f}%")
                L.append(f"| {kn} | " + " | ".join(cells) + " |")
            L.append("")
    # minimum m that brings the mean realised FNR back to <= alpha (+ Monte Carlo slack)
    L += ["## Minimum local sample size", "",
          f"Smallest m at which the strategy is safe and useful: mean realised FNR ≤ α + 0.01 **and** mean % of pCR "
          f"cleared ≥ {int(100 * USEFUL)}% (— = not reached by m = 75). For reference, the label-free strategies "
          "need m = 0 if they meet the same bar.", "",
          "| Model | α | I-SPY 2 threshold | weighted (all) | weighted (core) | local | pooled | balanced | Mondrian | NP local |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for mod, label in MODELS.items():
        for a in (0.10, 0.05):
            cell = []
            for k in ("ispy2", "weighted", "weighted_core", "local", "pooled", "balanced", "mondrian", "np_local"):
                r = summ[(summ.model == mod) & (summ.alpha == a) & (summ.strategy == k) & (summ.mean_fnr <= a + 0.01)
                         & (summ.mean_yield_pcr >= USEFUL)]
                cell.append(str(int(r.m.min())) if len(r) else "—")
            L.append(f"| {label} | {a:.2f} | " + " | ".join(cell) + " |")
    (ROOT / "reports/a1_recertify.md").write_text("\n".join(L) + "\n")
    plot(summ)
    print("\n".join(L))


def plot(summ):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    a = 0.10
    show = ["ANCHOR_fused", "ANCHOR_tab_bed", "B2_multifeature_subtype"]
    colors = {"ispy2": "#7f7f7f", "weighted": "#9467bd", "weighted_core": "#e377c2", "local": "#1f77b4",
              "pooled": "#2ca02c", "balanced": "#17becf", "mondrian": "#ff7f0e", "np_local": "#d62728"}
    fig, ax = plt.subplots(2, len(show), figsize=(4.2 * len(show), 6.4), sharex=True)
    for j, mod in enumerate(show):
        for k, c in colors.items():
            r = summ[(summ.model == mod) & (summ.alpha == a) & (summ.strategy == k)].sort_values("m")
            if k in ("ispy2", "weighted", "weighted_core"):
                r0 = r[r.m == 0]
                for i, col in ((0, "mean_fnr"), (1, "mean_yield_pcr")):
                    ax[i, j].axhline(r0[col].iloc[0], color=c, ls="--", lw=1, label=k)
            else:
                ax[0, j].plot(r.m, r.mean_fnr, "o-", color=c, label=k)
                ax[1, j].plot(r.m, r.mean_yield_pcr, "o-", color=c, label=k)
        ax[0, j].axhline(a, color="k", lw=0.8)
        ax[0, j].set_title(MODELS[mod], fontsize=10)
        ax[0, j].set_ylabel("mean realised FNR"); ax[1, j].set_ylabel("% of pCR cleared")
        ax[1, j].set_xlabel("labelled local patients (m)")
    ax[0, 0].legend(fontsize=7)
    fig.suptitle("A1: recertifying the α = 10% threshold on I-SPY 1", fontsize=11)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_a1_recertify.png", dpi=120); plt.close(fig)


if __name__ == "__main__":
    main()
