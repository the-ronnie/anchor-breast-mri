"""Tier 3 (T3.6 / T3.7): late fusion + ablation table. Train / cal only; the test split is untouched here.

Fusion (pre-specified 14 Oct 2026, before the Siamese results existed):
  ANCHOR_fused     = logistic stacker on [logit(ANCHOR_tab_core), logit(anchor)]   (primary; transportable to I-SPY 1)
  ANCHOR_fused_bed = same with ANCHOR_tab_bed                                      (secondary)
  Stacker fitted on train out-of-fold scores; its own train scores are out-of-fold over the frozen CV folds.
  Cal / test scores use the tabular model refit on train and the 5-seed deep ensemble mean.
  Deferral: a cal patient is deferred when the 5 per-seed fused scores fall on both sides of the CRC threshold.

Ablation table (cal split; rule-out = 200 random half-splits of cal, as in Tier 2):
  AUROC (train OOF, cal) with 95% CI, DeLong p vs B2 on cal, mean FNR and % of pCR cleared at alpha = 10%,
  per-subtype % of pCR cleared (TN, HER2+) and its difference vs B2 across the same half-splits,
  and Youden (train OOF) vs conformal threshold for the fused model.
Outputs: preds/ANCHOR_fused*.csv, reports/tier3_ablation.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_curve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import apply_threshold, crc_threshold, rule_out_metrics  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, delong_test  # noqa: E402

PRED = ROOT / "preds"
HER2P = ("HR+/HER2+", "HR-/HER2+")


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def load(name):
    f = PRED / f"{name}.csv"
    return pd.read_csv(f).set_index("patient_id") if f.exists() else None


def fuse(tab_name, deep_name, out_name):
    tab, deep = load(tab_name), load(deep_name)
    if tab is None or deep is None:
        return None
    d = tab[["split", "fold", "y", "subtype"]].join(tab.score.rename("s_tab")).join(deep.score.rename("s_deep"), how="inner")
    d = d.dropna(subset=["s_tab", "s_deep"])
    X = np.column_stack([logit(d.s_tab), logit(d.s_deep)])
    tr = (d.split == "train").values
    out = pd.Series(np.nan, index=d.index)
    for k in range(5):  # out-of-fold stacker scores on train
        fit, val = tr & (d.fold != k).values, tr & (d.fold == k).values
        out[val] = LogisticRegression().fit(X[fit], d.y[fit]).predict_proba(X[val])[:, 1]
    st = LogisticRegression().fit(X[tr], d.y[tr])
    out[~tr] = st.predict_proba(X[~tr])[:, 1]
    res = d[["split", "fold", "y", "subtype"]].assign(score=out.values).reset_index()
    res.to_csv(PRED / f"{out_name}.csv", index=False)
    seeds = PRED / f"{deep_name}_seeds.csv"  # per-seed fused scores for deferral
    if seeds.exists():
        sd = pd.read_csv(seeds).set_index("patient_id")
        cols = [c for c in sd.columns if c.startswith("seed")]
        rows = d.index[~tr].intersection(sd.index)
        per = {c: st.predict_proba(np.column_stack([logit(d.s_tab[rows]), logit(sd.loc[rows, c])]))[:, 1] for c in cols}
        pd.DataFrame(per, index=rows).rename_axis("patient_id").reset_index().to_csv(PRED / f"{out_name}_seeds.csv", index=False)
    print(f"{out_name}: stacker coef (tab, deep) = {np.round(st.coef_[0], 3)}, intercept {st.intercept_[0]:.3f}")
    return st


def halfsplit_yield(cal, alpha=0.10, n=200, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        idx = rng.permutation(len(cal)); h = len(cal) // 2
        a, b = cal.iloc[idx[:h]], cal.iloc[idx[h:]]
        lam = crc_threshold(a.score[a.y == 1], alpha)
        cl = apply_threshold(b.score, lam)
        m = rule_out_metrics(cl, b.y)
        for name, mask in (("TN", b.subtype == "TN"), ("HER2+", b.subtype.isin(HER2P))):
            neg = mask & (b.y == 0)
            m[f"yield_pcr_{name}"] = float((cl & neg.values).sum() / max(neg.sum(), 1))
        rows.append(m)
    return pd.DataFrame(rows)


def main():
    fuse("ANCHOR_tab_core", "anchor", "ANCHOR_fused")
    fuse("ANCHOR_tab_bed", "anchor", "ANCHOR_fused_bed")
    names = [("B0_clinical", "Clinical only"), ("B2_multifeature_subtype", "B2 volume + shape + BPE + subtype"),
             ("B3_radiomics", "B3 radiomics (L1)"), ("ANCHOR_tab_core", "Tabular: B2 + tumour-bed features (core)"),
             ("ANCHOR_tab_bed", "Tabular: B2 + tumour-bed features (all)"),
             ("b5_t3", "Deep: T3 only, no bed (B5)"), ("anchor_t3only", "Deep: T3 + bed, no T0 (no Δ)"),
             ("anchor_nobed", "Deep: Siamese T0/T3, no bed"), ("anchor", "Deep: Siamese T0/T3 + bed"),
             ("ANCHOR_fused", "**ANCHOR fused (tab-core + Siamese)**"), ("ANCHOR_fused_bed", "ANCHOR fused (tab-all + Siamese)")]
    ref = load("B2_multifeature_subtype")
    refcal = ref[ref.split == "cal"]
    ref_hs = halfsplit_yield(refcal.reset_index())
    L = ["# Tier 3 ablation table (train OOF / cal; test untouched)", "",
         "Rule-out: CRC at α = 10%, 200 random half-splits of cal (threshold on one half, evaluated on the other). "
         "Δ vs B2 = mean (2.5–97.5 percentile) of the per-split difference in % of pCR cleared.", "",
         "| Model | Train OOF AUROC | Cal AUROC | DeLong p vs B2 (cal) | Mean FNR | % pCR cleared | TN: % pCR cleared (Δ vs B2) | HER2+: % pCR cleared (Δ vs B2) |",
         "|---|---|---|---|---|---|---|---|"]
    fmt = lambda t: f"{t[0]:.3f} ({t[1]:.2f}–{t[2]:.2f})"  # noqa: E731
    for key, label in names:
        d = load(key)
        if d is None:
            L.append(f"| {label} | not run | | | | | | |")
            continue
        tr, cal = d[d.split == "train"].dropna(subset=["score"]), d[d.split == "cal"]
        p = delong_test(cal.y.values, cal.score.values, refcal.score.reindex(cal.index).values)[3] if key != "B2_multifeature_subtype" else np.nan
        hs = halfsplit_yield(cal.reset_index())
        cell = []
        for sub in ("TN", "HER2+"):
            diff = hs[f"yield_pcr_{sub}"] - ref_hs[f"yield_pcr_{sub}"]
            cell.append(f"{100 * hs[f'yield_pcr_{sub}'].mean():.0f}% ({100 * diff.mean():+.0f}, "
                        f"{100 * diff.quantile(0.025):+.0f} to {100 * diff.quantile(0.975):+.0f})")
        L.append(f"| {label} | {fmt(bootstrap_ci(tr.y.values, tr.score.values))} | {fmt(bootstrap_ci(cal.y.values, cal.score.values))} | "
                 f"{'' if np.isnan(p) else f'{p:.3f}'} | {hs.fnr.mean():.3f} | {100 * hs.yield_pcr.mean():.0f}% | {cell[0]} | {cell[1]} |")
    fu = load("ANCHOR_fused")
    if fu is not None:
        tr, cal = fu[fu.split == "train"], fu[fu.split == "cal"]
        fpr, tpr, thr = roc_curve(tr.y, tr.score)
        lam_y = thr[np.argmax(tpr - fpr)]
        lam_c = crc_threshold(cal.score[cal.y == 1].values, 0.10)
        L += ["", "## Youden vs conformal threshold (ANCHOR fused, evaluated on cal)", "",
              "| Threshold | λ | FNR | % of all cleared | % of pCR cleared |", "|---|---|---|---|---|"]
        for nm, lam in (("Youden (train OOF)", lam_y), ("Conformal α = 10% (cal)", lam_c)):
            m = rule_out_metrics(apply_threshold(cal.score.values, lam), cal.y.values)
            L.append(f"| {nm} | {lam:.3f} | {m['fnr']:.3f} | {100 * m['yield_all']:.0f}% | {100 * m['yield_pcr']:.0f}% |")
        sp = PRED / "ANCHOR_fused_seeds.csv"
        if sp.exists():
            S = pd.read_csv(sp).set_index("patient_id")
            S = S.loc[S.index.intersection(cal.index)]
            below = S.values < lam_c
            defer = below.any(1) & ~below.all(1)
            L += ["", f"Deferral (5-seed disagreement across the α = 10% threshold, cal): {100 * defer.mean():.1f}% of patients."]
    (ROOT / "reports/tier3_ablation.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
