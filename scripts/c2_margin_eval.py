"""C2: does the 5 mm tumour-bed margin matter? ANCHOR-tab-core refit with bed features at margins 0 / 3 / 5 / 10 mm.

Inputs: data/derived*/margin_features.csv (scripts/c2_margin_features.py on Ada, from the frozen 1 mm crops),
frozen feature tables, labels from the split and the external score files. The non-bed ANCHOR-tab-core inputs are
unchanged; the 7 bed features are replaced by their crop-based margin-m versions ("frozen" row = the original
native-grid bed features, for reference). Logistic regression exactly as baselines_tier1; CRC alpha = 0.10 on cal.
Output: reports/c2_margin.md
"""
import json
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
from anchor.eval.metrics import clopper_pearson  # noqa: E402

NONBED = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity",
          "pch_ftv_ml", "pch_ftv_ld_mm"]
BED = ["bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean",
       "bed_T3_washout", "T3_ftv_frac_inside_bed"]
MARGINS = (0, 3, 5, 10)


def table(cohort):
    if (ROOT / "data" / cohort / "features_table.csv").exists():
        f = pd.read_csv(ROOT / "data" / cohort / "features_table.csv")
    else:
        f = pd.DataFrame([json.loads(p.read_text()) for p in (ROOT / "data" / cohort / "features").glob("*.json")])
    f = f.rename(columns={"pid": "patient_id"})
    f["log_T0_ftv"], f["log_T3_ftv"] = np.log1p(f.T0_ftv_ml), np.log1p(f.T3_ftv_ml)
    m = pd.read_csv(ROOT / "data" / cohort / "margin_features.csv")
    if cohort == "derived":
        m["patient_id"] = m.patient_id.astype(int)
    else:
        f["patient_id"], m["patient_id"] = f.patient_id.astype(str), m.patient_id.astype(str)
    return f.merge(m, on="patient_id", how="left")


def design(d, cols, ref=None, med=None):
    X = d[cols].astype(float).replace([np.inf, -np.inf], np.nan)
    for s in ("HR+/HER2-", "HR-/HER2+", "TN"):
        X[f"sub_{s}"] = (d.subtype == s).astype(float).values
    return X.fillna(med) if med is not None else X


def main():
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    d2 = sp.merge(table("derived"), on="patient_id")
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype"]].merge(table("derived_ispy1"), on="patient_id")
    en = pd.read_csv(ROOT / "preds/ext_nact_scores.csv")[["patient_id", "y", "subtype"]].merge(table("derived_nact"), on="patient_id")
    tr, cal, te = (d2[d2.split == s] for s in ("train", "cal", "test"))
    L = ["# C2: tumour-bed margin sensitivity (ANCHOR-tab-core, α = 0.10)", "",
         "Bed features recomputed from the frozen 1 mm crops for margins 0 / 3 / 5 / 10 mm (exact distance transforms of the "
         "5 mm bed); all other inputs unchanged. 'frozen' = original native-grid features. Cal halves: 200 random halves.", "",
         f"Median bed volume (I-SPY 2, mL): " + ", ".join(f"{m} mm {d2[f'm{m}_bed_ml'].median():.1f}" for m in MARGINS) +
         f"; median residual FTV in bed (mL): " + ", ".join(f"{m} mm {d2[f'm{m}_bed_resid_ftv_ml'].median():.2f}" for m in MARGINS) + ".", "",
         "| Bed features | bed residue AUROC (train+cal) | Train OOF AUROC | Cal AUROC | Cal halves FNR / % pCR | Test FNR / % pCR | "
         "I-SPY 1 FNR (95% CI) / % pCR | NACT missed / residual |", "|---|---|---|---|---|---|---|---|"]
    variants = [("frozen (5 mm, native grid)", BED)] + [(f"{m} mm (crop)", [f"m{m}_{c}" for c in BED]) for m in MARGINS]
    for name, bed in variants:
        cols = NONBED + bed
        med = design(tr, cols).median()
        Xtr, ytr = design(tr, cols, med=med).values, tr.y.values
        mk = lambda: make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))  # noqa: E731
        oof = np.full(len(tr), np.nan)
        for k in range(5):
            f = tr.cv_fold.values == k
            oof[f] = mk().fit(Xtr[~f], ytr[~f]).predict_proba(Xtr[f])[:, 1]
        m = mk().fit(Xtr, ytr)
        sc = lambda d: m.predict_proba(design(d, cols, med=med).values)[:, 1]  # noqa: E731
        s_cal, s_te, s_1, s_n = sc(cal), sc(te), sc(e1), sc(en)
        lam = crc_threshold(s_cal[cal.y.values == 1], 0.10)
        rng = np.random.default_rng(0); hs = []
        for _ in range(200):
            idx = rng.permutation(len(cal)); h = len(cal) // 2
            a, b = idx[:h], idx[h:]
            l = crc_threshold(s_cal[a][cal.y.values[a] == 1], 0.10); c = s_cal[b] < l; yb = cal.y.values[b]
            hs.append(((c & (yb == 1)).sum() / (yb == 1).sum(), (c & (yb == 0)).sum() / (yb == 0).sum()))
        hs = np.array(hs).mean(0)
        def ev(s, y):
            c = s < lam; fn = int((c & (y == 1)).sum()); n1 = int((y == 1).sum())
            return fn, n1, (c & (y == 0)).sum() / max((y == 0).sum(), 1)
        fn_t, n_t, yt = ev(s_te, te.y.values); fn1, n1, y1 = ev(s_1, e1.y.values.astype(int)); fnn, nn, _ = ev(s_n, en.y.values.astype(int))
        lo, hi = clopper_pearson(fn1, n1)
        tc = d2[d2.split != "test"]; v = tc[bed[0]].astype(float).values; ok = np.isfinite(v)
        a_bed = roc_auc_score(tc.y.values[ok], v[ok])
        L.append(f"| {name} | {max(a_bed, 1 - a_bed):.3f} | {roc_auc_score(ytr, oof):.3f} | {roc_auc_score(cal.y, s_cal):.3f} | "
                 f"{hs[0]:.3f} / {100 * hs[1]:.0f}% | {fn_t / n_t:.3f} / {100 * yt:.0f}% | {fn1 / n1:.3f} ({lo:.2f}–{hi:.2f}) / {100 * y1:.0f}% | "
                 f"{fnn} / {nn} |")
    (ROOT / "reports/c2_margin.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
