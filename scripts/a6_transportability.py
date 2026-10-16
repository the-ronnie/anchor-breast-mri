"""A6: label-free feature-transportability screen before deployment.

The BPE proxy and the bed enhancement fraction broke the guarantee on I-SPY 1 (Tier 4); we caught that only by
reasoning about mask definitions beforehand. Here the screen is automatic and uses *unlabelled* target data only:
  per feature: standardised mean difference (SMD, pooled SD) and a univariate domain AUROC
               (how well the feature alone tells I-SPY 2 from I-SPY 1, direction-free)
  flag:        |SMD| > SMD_MAX  or  domain AUROC > AUC_MAX
Then ANCHOR-tab (B2 + bed features + subtype) is refit on I-SPY 2 train without the flagged features, exactly as
in scripts/baselines_tier1.py, thresholded with CRC on I-SPY 2 cal (alpha = 0.10), and scored on I-SPY 1.
Labels (I-SPY 1 y from preds/ext_ispy1_scores.csv) are used only for the final evaluation.
Outputs: reports/a6_transportability.md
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
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402

B2 = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity",
      "T0_bpe_mean", "T3_bpe_mean", "pch_ftv_ml", "pch_ftv_ld_mm"]
BED = ["bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_enh_frac", "bed_T3_pe_mean", "bed_T3_pe_p95",
       "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]
HAND = ("T0_bpe_mean", "T3_bpe_mean", "bed_T3_enh_frac")  # the pre-specified Tier 4 exclusion (ANCHOR-tab-core)
SMD_MAX, AUC_MAX = 0.5, 0.70
ALPHA = 0.10


def load():
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    f2 = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    d2 = sp.merge(f2, on="patient_id")
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype"]]
    f1 = pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"})
    d1 = e.merge(f1, on="patient_id")
    for d in (d2, d1):
        d["log_T0_ftv"], d["log_T3_ftv"] = np.log1p(d.T0_ftv_ml), np.log1p(d.T3_ftv_ml)
    return d2, d1


def screen(d2, d1, cols):
    rows = []
    for c in cols:
        a = d2[c].astype(float).replace([np.inf, -np.inf], np.nan).dropna()
        b = d1[c].astype(float).replace([np.inf, -np.inf], np.nan).dropna()
        smd = (b.mean() - a.mean()) / np.sqrt((a.var() + b.var()) / 2 + 1e-12)
        auc = roc_auc_score(np.r_[np.zeros(len(a)), np.ones(len(b))], np.r_[a.values, b.values])
        auc = max(auc, 1 - auc)
        rows.append({"feature": c, "ispy2_median": a.median(), "ispy1_median": b.median(), "smd": smd, "domain_auc": auc,
                     "flag": abs(smd) > SMD_MAX or auc > AUC_MAX, "hand_excluded": c in HAND})
    return pd.DataFrame(rows)


def design(d, cols, ref_cols=None, med=None):
    X = d[list(cols)].astype(float).replace([np.inf, -np.inf], np.nan)
    X = X.join(pd.get_dummies(d.subtype.astype(str), prefix="subtype", drop_first=False).astype(float))
    X = X.drop(columns=[c for c in X.columns if c == "subtype_HR+/HER2+"])  # = drop_first in baselines_tier1
    if ref_cols is not None:
        X = X.reindex(columns=ref_cols, fill_value=0.0)
    return X.fillna(med) if med is not None else X


def fit_eval(name, cols, d2, d1):
    tr, ca = d2[d2.split == "train"], d2[d2.split == "cal"]
    Xtr = design(tr, cols)
    med = Xtr.median()
    Xtr = Xtr.fillna(med)
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
    m.fit(Xtr.values, tr.y.values)
    sc = lambda d: m.predict_proba(design(d, cols, list(Xtr.columns), med).values)[:, 1]  # noqa: E731
    s_cal, s_ext = sc(ca), sc(d1)
    lam = crc_threshold(s_cal[ca.y.values == 1], ALPHA)
    y = d1.y.values.astype(int)
    cl = s_ext < lam
    fn = int((cl & (y == 1)).sum())
    return {"model": name, "n_features": len(cols), "cal_auroc": roc_auc_score(ca.y, s_cal),
            "ext_auroc": bootstrap_ci(y, s_ext)[0], "fnr": fn / (y == 1).sum(), "fnr_ci": clopper_pearson(fn, int((y == 1).sum())),
            "yield_pcr": (cl & (y == 0)).sum() / (y == 0).sum(), "npv": (cl & (y == 0)).sum() / max(cl.sum(), 1),
            "held": clopper_pearson(fn, int((y == 1).sum()))[0] <= ALPHA}, s_cal, ca


def main():
    d2, d1 = load()
    S = screen(d2, d1, B2 + BED)
    flagged = S[S.flag].feature.tolist()
    variants = [("ANCHOR-tab, all features (frozen spec)", B2 + BED),
                ("ANCHOR-tab-core, hand-picked exclusion (Tier 4 pre-registration)", [c for c in B2 + BED if c not in HAND]),
                (f"ANCHOR-tab, automatic screen (drops {len(flagged)})", [c for c in B2 + BED if c not in flagged])]
    res = []
    for name, cols in variants:
        r, s_cal, ca = fit_eval(name, cols, d2, d1)
        res.append(r)
        if "frozen" in name or "hand-picked" in name:  # sanity: refit must reproduce the frozen cal scores
            ref = pd.read_csv(ROOT / f"preds/{'ANCHOR_tab_bed' if 'frozen' in name else 'ANCHOR_tab_core'}.csv")
            ref = ref[ref.split == "cal"].set_index("patient_id").score.reindex(ca.patient_id).values
            r["refit_max_diff"] = float(np.abs(ref - s_cal).max())
    L = ["# A6: label-free feature-transportability screen (I-SPY 2 → I-SPY 1)", "",
         f"Flag a feature when |SMD| > {SMD_MAX} or its univariate domain AUROC > {AUC_MAX} (I-SPY 2 all 865 vs "
         "I-SPY 1, no labels). The model is then refit on I-SPY 2 train without the flagged features, thresholded by CRC "
         f"on I-SPY 2 cal (α = {ALPHA}) and evaluated once on the 112 labelled I-SPY 1 patients.", "",
         "## Screen", "", "| Feature | I-SPY 2 median | I-SPY 1 median | SMD | Domain AUROC | Flagged | In the hand-picked exclusion |",
         "|---|---|---|---|---|---|---|"]
    for _, r in S.sort_values("domain_auc", ascending=False).iterrows():
        L.append(f"| {r.feature} | {r.ispy2_median:.3g} | {r.ispy1_median:.3g} | {r.smd:+.2f} | {r.domain_auc:.2f} | "
                 f"{'**yes**' if r.flag else 'no'} | {'yes' if r.hand_excluded else ''} |")
    L += ["", "## Effect on the external guarantee (α = 0.10)", "",
          "| Model | Features | Cal AUROC | I-SPY 1 AUROC | I-SPY 1 FNR (95% CI) | % pCR cleared | NPV | Guarantee held? |",
          "|---|---|---|---|---|---|---|---|"]
    for r in res:
        L.append(f"| {r['model']} | {r['n_features']} | {r['cal_auroc']:.3f} | {r['ext_auroc']:.3f} | {r['fnr']:.3f} "
                 f"({r['fnr_ci'][0]:.3f}–{r['fnr_ci'][1]:.3f}) | {100 * r['yield_pcr']:.0f}% | {r['npv']:.2f} | "
                 f"{'yes' if r['held'] else '**no**'} |")
    chk = "; ".join(f"{r['model'].split(',')[0]} refit vs frozen cal scores max |diff| {r['refit_max_diff']:.1e}"
                    for r in res if "refit_max_diff" in r)
    L += ["", f"Reproduction check: {chk}.", "", f"Flagged automatically: {', '.join(flagged) or 'none'}.", "",
          "## Sensitivity to the flag cutoff (domain AUROC only)", "",
          "| Cutoff | Features dropped | I-SPY 1 FNR (95% CI) | % pCR cleared | NPV | Held? | BPE means dropped? |",
          "|---|---|---|---|---|---|---|"]
    for cut in (0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.95):
        drop = S[S.domain_auc > cut].feature.tolist()
        r, _, _ = fit_eval(f"cut {cut}", [c for c in B2 + BED if c not in drop], d2, d1)
        L.append(f"| {cut:.2f} | {len(drop)} | {r['fnr']:.3f} ({r['fnr_ci'][0]:.3f}–{r['fnr_ci'][1]:.3f}) | "
                 f"{100 * r['yield_pcr']:.0f}% | {r['npv']:.2f} | {'yes' if r['held'] else '**no**'} | "
                 f"{'yes' if {'T0_bpe_mean', 'T3_bpe_mean'} & set(drop) else 'no'} |")
    L += ["", "## Which feature broke the guarantee? (post hoc, uses I-SPY 1 labels: diagnostic only)", "",
          "ANCHOR-tab refit with one feature (or one group) removed at a time.", "",
          "| Removed | I-SPY 1 FNR (95% CI) | % pCR cleared | Held? |", "|---|---|---|---|"]
    groups = [("nothing", [])] + [(c, [c]) for c in B2 + BED] + [("both BPE means", ["T0_bpe_mean", "T3_bpe_mean"])]
    for gname, drop in groups:
        r, _, _ = fit_eval(gname, [c for c in B2 + BED if c not in drop], d2, d1)
        L.append(f"| {gname} | {r['fnr']:.3f} ({r['fnr_ci'][0]:.3f}–{r['fnr_ci'][1]:.3f}) | {100 * r['yield_pcr']:.0f}% | "
                 f"{'yes' if r['held'] else '**no**'} |")
    (ROOT / "reports/a6_transportability.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
