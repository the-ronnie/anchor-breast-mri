"""Tier 4 (T4.2): one-shot external evaluation on I-SPY 1, as pre-registered in reports/tier4_preregistration.md.

Tabular models are refit on I-SPY 2 train exactly as in scripts/baselines_tier1.py. The refit is checked to
reproduce preds/<model>.csv on the I-SPY 2 cal split before anything external is scored. Deep-model scores
come from preds/<model>_ext_ispy1.csv (written by anchor.models.deep --external). Thresholds are fitted on the
I-SPY 2 cal split only (conformal risk control, plain and Mondrian by subtype) and applied unchanged.

Usage:
  python scripts/evaluate_external.py --check            # no labels: refit reproduction + cohort counts only
  python scripts/evaluate_external.py --unlock --reason "T4.2 after Tier 3 freeze (tag ...)"
The --unlock run reads the locked I-SPY 1 clinical file once and is logged in reports/test_access_log.csv.
"""
import argparse
import csv
import datetime as dt
import getpass
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegressionCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import apply_threshold, crc_threshold, mondrian_thresholds, rule_out_metrics  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402

DER2, DER1 = ROOT / "data/derived", ROOT / "data/derived_ispy1"
LOCKED = ROOT / "data/locked/I-SPY-1-All-Patient-Clinical-and-Outcome-Data.xlsx"
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]

B2 = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity",
      "T0_bpe_mean", "T3_bpe_mean", "pch_ftv_ml", "pch_ftv_ld_mm"]
BED = ["bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_enh_frac", "bed_T3_pe_mean", "bed_T3_pe_p95",
       "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]
CORE = [c for c in B2 + BED if c not in ("T0_bpe_mean", "T3_bpe_mean", "bed_T3_enh_frac")]
SPECS = {  # name -> (columns, one-hot subtype?, L1?)  -- identical to scripts/baselines_tier1.py
    "B1_ftv_T3": (["log_T3_ftv"], False, False),
    "B1_ftv_T3_pch": (["log_T3_ftv", "pch_ftv_ml"], False, False),
    "B2_multifeature_subtype": (B2, True, False),
    "ANCHOR_tab_bed": (B2 + BED, True, False),
    "ANCHOR_tab_core": (CORE, True, False),
    "B3_radiomics": ("rad", True, True),
}


def prep(d):
    d = d.copy()
    d["log_T0_ftv"], d["log_T3_ftv"] = np.log1p(d.T0_ftv_ml), np.log1p(d.T3_ftv_ml)
    return d


def design(d, cols, onehot, train_mask, ref_cols=None):
    X = d[list(cols)].astype(float).replace([np.inf, -np.inf], np.nan)
    if onehot:
        X = X.join(pd.get_dummies(d.subtype.astype(str), prefix="subtype").astype(float))
    if ref_cols is not None:  # external: same columns / order as train design
        X = X.reindex(columns=ref_cols, fill_value=0.0)
    return X


def fit_model(name, d2, rcols):
    cols, oh, l1 = SPECS[name]
    cols = rcols if cols == "rad" else cols
    tr = (d2.split == "train").values
    X = design(d2, cols, oh, tr)
    if oh:  # baselines_tier1 uses drop_first=True on the subtype one-hot
        X = X.drop(columns=[c for c in X.columns if c == "subtype_HR+/HER2+"])
    med = X[tr].median()
    X = X.fillna(med)
    kw = dict(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000)
    if l1:
        kw.update(penalty="l1", solver="saga")
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(**kw)).fit(X[tr].values, d2.y[tr].values)
    return m, list(X.columns), med


def score(m, cols, med, d, rcols, name):
    c, oh, _ = SPECS[name]
    X = design(d, rcols if c == "rad" else c, oh, None, ref_cols=cols).fillna(med)
    return m.predict_proba(X.values)[:, 1]


def load_ispy2():
    f = pd.read_csv(DER2 / "features_table.csv").rename(columns={"pid": "patient_id"})
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    d = prep(sp.merge(f, on="patient_id"))
    rad = pd.read_csv(DER2 / "radiomics.csv").rename(columns={"pid": "patient_id"})
    d = d.merge(rad, on="patient_id", how="left")
    rcols = [c for c in rad.columns if c.startswith("rad_") and d[c].notna().mean() > 0.8]
    return d, rcols


def load_ispy1():
    f = pd.DataFrame([json.loads(p.read_text()) for p in sorted((DER1 / "features").glob("*.json"))])
    f = f.rename(columns={"pid": "patient_id"})
    f = f[(f.T0_nphases >= 3) & (f.T3_nphases >= 3)]  # pre-registered exclusion
    rad = DER1 / "radiomics.csv"
    if rad.exists():
        f = f.merge(pd.read_csv(rad).rename(columns={"pid": "patient_id"}), on="patient_id", how="left")
    return prep(f)


def read_locked():
    """I-SPY 1 covariates + pCR. Columns are located by name; fails loudly if the expected fields are absent."""
    xl = pd.read_excel(LOCKED, sheet_name=None)
    frames = [df for df in xl.values() if any(str(c).upper() == "SUBJECTID" for c in df.columns)]
    d = frames[0]
    for other in frames[1:]:
        d = d.merge(other, on=[c for c in d.columns if str(c).upper() == "SUBJECTID"][0], how="outer", suffixes=("", "_dup"))
    up = {str(c).upper().replace(" ", ""): c for c in d.columns}
    need = {"SUBJECTID": None, "PCR": None, "HRPOS": None, "HER2MOSTPOS": None}
    for k in need:
        if k not in up:
            sys.exit(f"locked file: column {k} not found; columns = {list(d.columns)}")
        need[k] = up[k]
    out = pd.DataFrame({"patient_id": "ISPY1_" + d[need["SUBJECTID"]].astype(int).astype(str),
                        "pcr": pd.to_numeric(d[need["PCR"]], errors="coerce"),
                        "hr": pd.to_numeric(d[need["HRPOS"]], errors="coerce"),
                        "her2": pd.to_numeric(d[need["HER2MOSTPOS"]], errors="coerce")})
    out["subtype"] = np.select([(out.hr == 1) & (out.her2 == 0), (out.hr == 1) & (out.her2 == 1),
                                (out.hr == 0) & (out.her2 == 1), (out.hr == 0) & (out.her2 == 0)], SUBS, None)
    out["y"] = 1 - out.pcr
    return out


def rule_out(cal, ext, alpha):
    pos = cal.score[cal.y == 1].values
    lam = crc_threshold(pos, alpha)
    res = {"plain": rule_out_metrics(apply_threshold(ext.score.values, lam), ext.y.values) | {"lambda": lam}}
    th = mondrian_thresholds(cal.score.values, cal.y.values, cal.subtype.values, alpha)
    res["mondrian"] = rule_out_metrics(apply_threshold(ext.score.values, th, ext.subtype.values), ext.y.values)
    n_pos = int((ext.y == 1).sum())
    for k in res:
        res[k]["fnr_ci95"] = clopper_pearson(res[k]["fn"], n_pos)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--unlock", action="store_true")
    ap.add_argument("--reason", default="")
    ap.add_argument("--deep", nargs="*", default=["anchor", "b5_t3"])
    a = ap.parse_args()
    d2, rcols = load_ispy2()
    d1 = load_ispy1()
    print(f"I-SPY 1 cohort after pre-registered exclusions: {len(d1)}")
    models = {}
    for name in SPECS:
        m, cols, med = fit_model(name, d2, rcols)
        cal = d2.split == "cal"
        ref = pd.read_csv(ROOT / f"preds/{name}.csv").set_index("patient_id").score
        mine = pd.Series(score(m, cols, med, d2[cal], rcols, name), index=d2.patient_id[cal])
        dev = float((mine - ref.reindex(mine.index)).abs().max())
        print(f"{name}: refit reproduces frozen cal scores, max |diff| = {dev:.2e}")
        if dev > (2e-3 if SPECS[name][2] else 1e-6):  # L1 (saga) refits agree only to solver tolerance (~7e-4)
            sys.exit(f"{name}: refit does not reproduce the frozen model")
        models[name] = (m, cols, med)
    if not a.unlock:
        return
    if not a.reason:
        sys.exit("--reason required")
    log = ROOT / "reports" / "test_access_log.csv"
    with log.open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(),
                                 "tier4_external_ispy1", str(LOCKED.name), a.reason])
    lab = read_locked()
    d1 = d1.drop(columns=[c for c in ("subtype", "y") if c in d1]).merge(lab, on="patient_id", how="left")
    d1 = d1[d1.y.notna() & d1.subtype.notna()]
    print(f"with pCR and HR/HER2: {len(d1)}; residual {int(d1.y.sum())}, pCR {int((d1.y == 0).sum())}")
    out = {"n": len(d1), "n_residual": int(d1.y.sum()), "subtypes": d1.subtype.value_counts().to_dict(), "models": {}}
    scores = {}
    for name, (m, cols, med) in models.items():
        scores[name] = pd.Series(score(m, cols, med, d1, rcols, name), index=d1.patient_id.values)
    for name in a.deep:
        f = ROOT / f"preds/{name}_ext_ispy1.csv"
        if f.exists():
            scores[name] = pd.read_csv(f).set_index("patient_id").score.reindex(d1.patient_id.values)
    # Final fused ANCHOR (pre-specified in scripts/tier3_analysis.py): stacker on [logit(tab-core), logit(anchor)]
    if "ANCHOR_tab_core" in scores and "anchor" in scores and (ROOT / "preds/ANCHOR_fused.csv").exists():
        sys.path.insert(0, str(ROOT / "scripts"))
        import tier3_analysis as T3
        st = T3.fuse("ANCHOR_tab_core", "anchor", "ANCHOR_fused")  # deterministic refit from frozen OOF scores
        X = np.column_stack([T3.logit(scores["ANCHOR_tab_core"].values), T3.logit(scores["anchor"].values)])
        ok = np.isfinite(X).all(1)
        fz = np.full(len(X), np.nan)
        fz[ok] = st.predict_proba(X[ok])[:, 1]
        scores["ANCHOR_fused"] = pd.Series(fz, index=d1.patient_id.values)
    for name, s in scores.items():
        cal = pd.read_csv(ROOT / f"preds/{name}.csv")
        cal = cal[cal.split == "cal"]
        ext = pd.DataFrame({"score": s.values, "y": d1.y.values, "subtype": d1.subtype.values}).dropna()
        r = {"n": len(ext), "auroc": bootstrap_ci(ext.y.values, ext.score.values)}
        for alpha in (0.10, 0.05):
            r[f"alpha={alpha}"] = rule_out(cal, ext, alpha)
        out["models"][name] = r
        print(name, json.dumps(r, default=float)[:400])
    (ROOT / "reports/tier4_external.json").write_text(json.dumps(out, indent=1, default=float))
    per = d1[["patient_id", "y", "subtype"]].reset_index(drop=True)
    for name, s in scores.items():
        per[name] = s.values
    per.to_csv(ROOT / "preds/ext_ispy1_scores.csv", index=False)  # for subgroup audit, decision curves, gallery


if __name__ == "__main__":
    main()
