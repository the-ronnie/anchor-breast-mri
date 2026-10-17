"""E3: internal-external validation of the certified rule-out (does the guarantee transfer to an unseen site / vendor?).

The I-SPY 2 development cohort is split by a site proxy, never by patient: (a) IDC collection (`ispy2` vs `acrin_6698`,
different sets of trial sites), (b) scanner vendor of the pre-surgery DCE (GE / Siemens / Philips, leave one out).
For each held-out group H: models are fit on the frozen-split TRAIN patients outside H and thresholded by CRC on the
CAL patients outside H; every patient in H (train, cal and test) is then scored once. Same feature recipes and
logistic regression as scripts/baselines_tier1.py. Output: reports/e3_internal_external.md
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
from anchor.eval.metrics import clopper_pearson  # noqa: E402

B2 = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity",
      "T0_bpe_mean", "T3_bpe_mean", "pch_ftv_ml", "pch_ftv_ld_mm"]
BED = ["bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_enh_frac", "bed_T3_pe_mean", "bed_T3_pe_p95",
       "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]
CORE = [c for c in B2 + BED if c not in ("T0_bpe_mean", "T3_bpe_mean", "bed_T3_enh_frac")]
MODELS = {"ANCHOR-tab-core": (CORE, True), "ANCHOR-tab (with BPE)": (B2 + BED, True),
          "B2 (with BPE)": (B2, True), "B1 FTV": (["log_T3_ftv"], False)}
ALPHA = 0.10
SHORT = {"GE MEDICAL SYSTEMS": "GE", "SIEMENS": "Siemens", "Philips Medical Systems": "Philips"}


def load():
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    f = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    sc = pd.read_csv(ROOT / "data/derived/scanner_table.csv")
    sc = sc[sc.cohort == "ispy2"].assign(patient_id=lambda x: x.patient_id.astype(int))
    sc["vendor"] = sc.Manufacturer_T3.map(SHORT).fillna("other")
    d = sp.merge(f, on="patient_id").merge(sc[["patient_id", "vendor"]], on="patient_id", how="left")
    d["log_T0_ftv"], d["log_T3_ftv"] = np.log1p(d.T0_ftv_ml), np.log1p(d.T3_ftv_ml)
    return d


def design(d, cols, sub, med=None):
    X = d[cols].astype(float).replace([np.inf, -np.inf], np.nan)
    if sub:
        for s in ("HR+/HER2-", "HR-/HER2+", "TN"):
            X[f"sub_{s}"] = (d.subtype == s).astype(float).values
    return X.fillna(med) if med is not None else X


def run(d, held, label):
    out = []
    src, tgt = d[~held], d[held]
    tr, cal = src[src.split == "train"], src[src.split == "cal"]
    for name, (cols, sub) in MODELS.items():
        med = design(tr, cols, sub).median()
        m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
        m.fit(design(tr, cols, sub, med).values, tr.y.values)
        s_cal = m.predict_proba(design(cal, cols, sub, med).values)[:, 1]
        s_t = m.predict_proba(design(tgt, cols, sub, med).values)[:, 1]
        lam = crc_threshold(s_cal[cal.y.values == 1], ALPHA)
        y = tgt.y.values
        cl = s_t < lam
        fn, npos = int((cl & (y == 1)).sum()), int((y == 1).sum())
        lo, hi = clopper_pearson(fn, npos)
        out.append({"held_out": label, "model": name, "n_src_train": len(tr), "n_src_cal": len(cal), "n_target": len(tgt),
                    "target_pcr": float((y == 0).mean()), "auroc": roc_auc_score(y, s_t), "fn": fn, "npos": npos,
                    "fnr": fn / npos, "lo": lo, "hi": hi, "yield_pcr": (cl & (y == 0)).sum() / max((y == 0).sum(), 1),
                    "npv": (cl & (y == 0)).sum() / max(cl.sum(), 1)})
    return out


def main():
    d = load()
    rows = []
    rows += run(d, (d.collection_id == "acrin_6698").values, "collection: acrin_6698 (train on ispy2)")
    rows += run(d, (d.collection_id == "ispy2").values, "collection: ispy2 (train on acrin_6698)")
    for v in ("GE", "Siemens", "Philips"):
        rows += run(d, (d.vendor == v).values, f"vendor: {v} (train on the other two)")
    R = pd.DataFrame(rows)
    L = ["# E3: internal–external validation (held-out collection or scanner vendor), α = 0.10", "",
         "Fit on frozen-split TRAIN patients outside the held-out group, CRC threshold on CAL patients outside it; every "
         "held-out patient scored once. 'CI ok' = the 95% CI of the observed FNR includes or lies below α (not rejected); "
         "'point ok' = the observed FNR itself is ≤ α.", "",
         "| Held-out group | Source train / cal | Target n (pCR %) | Model | AUROC | Missed / residual = FNR (95% CI) | % pCR cleared | NPV | CI ok | point ok |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in R.iterrows():
        L.append(f"| {r.held_out} | {r.n_src_train} / {r.n_src_cal} | {r.n_target} ({100 * r.target_pcr:.0f}%) | {r.model} | "
                 f"{r.auroc:.3f} | {r.fn}/{r.npos} = {r.fnr:.3f} ({r.lo:.3f}–{r.hi:.3f}) | {100 * r.yield_pcr:.0f}% | {r.npv:.2f} | "
                 f"{'yes' if r.lo <= ALPHA else '**no**'} | {'yes' if r.fnr <= ALPHA else '**no**'} |")
    g = R.assign(ci=R.lo <= ALPHA, pt=R.fnr <= ALPHA).groupby("model")[["ci", "pt"]].agg(["sum", "size"])
    L += ["", "Not rejected (CI) / point estimate ≤ α, out of 5 held-out groups: " + "; ".join(
        f"{m} {int(r[('ci', 'sum')])}/5 and {int(r[('pt', 'sum')])}/5" for m, r in g.iterrows()) + "."]
    (ROOT / "reports/e3_internal_external.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
