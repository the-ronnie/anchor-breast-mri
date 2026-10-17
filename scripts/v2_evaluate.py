"""ANCHOR v2 (pre-registered in reports/v2_preregistration.md): frozen tab-core inputs + T1/T2 trajectory features,
optional B5 deep branch decided on train / cal only; CRC alpha = 0.10 on I-SPY 2 cal.

  python scripts/v2_evaluate.py --check                      # train / cal only: v2-tab vs frozen, deep-branch decision
  python scripts/v2_evaluate.py --unlock --reason "..."      # one logged look at I-SPY 2 test + I-SPY 1 transfer
Inputs: data/derived/features_table.csv, data/derived/long/features/*.json, data/derived_ispy1/features_table.csv,
data/derived_ispy1/long/features/*.json, preds/{anchor,anchor_seq,anchor_t0t3_64,ANCHOR_fused}.csv, ext_ispy1_scores.csv.
Outputs: reports/v2_results.md, preds/ANCHOR_v2.csv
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
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402

CORE = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity", "pch_ftv_ml",
        "pch_ftv_ld_mm", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean",
        "bed_T3_washout", "T3_ftv_frac_inside_bed"]
TRAJ = ["pch1_ftv_ml", "pch2_ftv_ml", "bed2_resid_ftv_ml", "chg12_persist", "chg23_persist", "chg23_new_frac", "pat3_radial_mean"]
ALPHA = 0.10


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def merged(frozen_csv, long_dir):
    f = pd.read_csv(frozen_csv).rename(columns={"pid": "patient_id"})
    f["patient_id"] = f.patient_id.astype(str)
    f["log_T0_ftv"], f["log_T3_ftv"] = np.log1p(f.T0_ftv_ml), np.log1p(f.T3_ftv_ml)
    L = pd.DataFrame([json.loads(p.read_text()) for p in Path(long_dir).glob("*.json")]).rename(columns={"pid": "patient_id"})
    L["patient_id"] = L.patient_id.astype(str)
    return f.merge(L[["patient_id"] + [c for c in TRAJ if c in L]], on="patient_id", how="left")


def design(d, med=None):
    X = d[CORE + TRAJ].astype(float).replace([np.inf, -np.inf], np.nan)
    for s in ("HR+/HER2-", "HR-/HER2+", "TN"):
        X[f"sub_{s}"] = (d.subtype == s).astype(float).values
    return X.fillna(med) if med is not None else X


def halves(s, y, n=200, seed=0):
    rng = np.random.default_rng(seed); r = []
    for _ in range(n):
        idx = rng.permutation(len(y)); h = len(y) // 2
        a, b = idx[:h], idx[h:]
        c = s[b] < crc_threshold(s[a][y[a] == 1], ALPHA)
        r.append(((c & (y[b] == 1)).sum() / (y[b] == 1).sum(), (c & (y[b] == 0)).sum() / (y[b] == 0).sum()))
    return np.array(r).mean(0)


def rule(s_cal, y_cal, s, y):
    lam = crc_threshold(s_cal[y_cal == 1], ALPHA)
    c = s < lam; fn, n1 = int((c & (y == 1)).sum()), int((y == 1).sum())
    return {"fn": fn, "npos": n1, "fnr": fn / n1, "ci": clopper_pearson(fn, n1), "yield": (c & (y == 0)).sum() / (y == 0).sum(),
            "auroc": bootstrap_ci(y, s)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--unlock", action="store_true")
    ap.add_argument("--reason", default="")
    a = ap.parse_args()
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id")
    tr, cal, te = (d2[d2.split == s].reset_index(drop=True) for s in ("train", "cal", "test"))
    med = design(tr).median()
    mk = lambda: make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))  # noqa: E731
    oof = np.full(len(tr), np.nan)
    for k in range(5):
        f = tr.cv_fold.values == k
        oof[f] = mk().fit(design(tr[~f], med).values, tr.y.values[~f]).predict_proba(design(tr[f], med).values)[:, 1]
    m = mk().fit(design(tr, med).values, tr.y.values)
    sc = lambda d: m.predict_proba(design(d, med).values)[:, 1]  # noqa: E731
    s_cal = sc(cal)
    y_cal = cal.y.values
    L = ["# ANCHOR v2 results", "", "Pre-registration: [v2_preregistration.md](v2_preregistration.md).", "",
         "## Train / cal (no test data)", "", "| Score | Train OOF AUROC | Cal AUROC | Cal halves: mean FNR / % pCR cleared |", "|---|---|---|---|"]
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    rows = {"frozen ANCHOR (fused)": fz.score.reindex(cal.patient_id).values, "v2-tab": s_cal}
    deep = {}
    for name in ("anchor", "anchor_seq", "anchor_t0t3_64"):
        p = ROOT / f"preds/{name}.csv"
        if p.exists():
            dd = pd.read_csv(p).assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
            deep[name] = dd
            rows[f"deep: {name}"] = dd.score.reindex(cal.patient_id).values
    for k, v in rows.items():
        h = halves(v, y_cal)
        tro = "" if k != "v2-tab" else f"{roc_auc_score(tr.y, oof):.3f}"
        L.append(f"| {k} | {tro} | {roc_auc_score(y_cal, v):.3f} | {h[0]:.3f} / {100 * h[1]:.0f}% |")
    use_deep, st = False, None
    if all(n in deep for n in ("anchor", "anchor_seq", "anchor_t0t3_64")):
        y_seq = halves(rows["deep: anchor_seq"], y_cal)[1]
        cond1 = y_seq > halves(rows["deep: anchor"], y_cal)[1] and y_seq > halves(rows["deep: anchor_t0t3_64"], y_cal)[1]
        trs = deep["anchor_seq"].score.reindex(tr.patient_id).values
        st = LogisticRegression().fit(np.c_[logit(oof), logit(trs)], tr.y.values)
        s_stack_cal = st.predict_proba(np.c_[logit(s_cal), logit(rows["deep: anchor_seq"])])[:, 1]
        cond2 = halves(s_stack_cal, y_cal)[1] > halves(s_cal, y_cal)[1]
        use_deep = bool(cond1 and cond2)
        L += ["", f"Deep-branch rule: anchor_seq beats both deep comparators on cal-halves yield: {cond1}; stacked v2 beats v2-tab: "
              f"{cond2} → **v2 {'includes' if use_deep else 'does not include'} the B5 deep branch**."]
    else:
        L += ["", "Deep-branch rule: B5 predictions not available yet → v2 = v2-tab (re-run --check when B5 lands)."]
    final = (lambda d, s_tab: st.predict_proba(np.c_[logit(s_tab), logit(deep["anchor_seq"].score.reindex(d.patient_id).values)])[:, 1]) \
        if use_deep else (lambda d, s_tab: s_tab)
    s_cal_v2 = final(cal, s_cal)
    if a.unlock:
        if not a.reason:
            sys.exit("--reason required")
        with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
            csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "v2",
                                     "preds/ANCHOR_v2.csv (test) + I-SPY 1", a.reason])
        s_te = final(te, sc(te))
        r_v2, r_fz = rule(s_cal_v2, y_cal, s_te, te.y.values), rule(fz.score.reindex(cal.patient_id).values, y_cal,
                                                                    fz.score.reindex(te.patient_id).values, te.y.values)
        L += ["", "## I-SPY 2 test (one logged access)", "", "| Model | AUROC (95% CI) | Missed / residual = FNR (95% CI) | % pCR cleared |", "|---|---|---|---|"]
        for k, r in (("frozen ANCHOR (fused)", r_fz), ("ANCHOR v2", r_v2)):
            L.append(f"| {k} | {r['auroc'][0]:.3f} ({r['auroc'][1]:.2f}–{r['auroc'][2]:.2f}) | {r['fn']}/{r['npos']} = {r['fnr']:.3f} "
                     f"({r['ci'][0]:.3f}–{r['ci'][1]:.3f}) | {100 * r['yield']:.0f}% |")
        i1p = ROOT / "data/derived_ispy1/long/features"
        if i1p.exists() and not use_deep:
            e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "ANCHOR_fused"]]
            d1 = e.merge(merged(ROOT / "data/derived_ispy1/features_table.csv", i1p), on="patient_id")
            r1, r1f = rule(s_cal_v2, y_cal, sc(d1), d1.y.values.astype(int)), rule(fz.score.reindex(cal.patient_id).values, y_cal,
                                                                                 d1.ANCHOR_fused.values, d1.y.values.astype(int))
            L += ["", f"## I-SPY 1 transfer ({len(d1)} labelled; T1 / T2 features for {int(d1.pch1_ftv_ml.notna().sum())} / "
                  f"{int(d1.pch2_ftv_ml.notna().sum())})", "", "| Model | AUROC | Missed / residual = FNR (95% CI) | % pCR cleared |", "|---|---|---|---|"]
            for k, r in (("frozen ANCHOR (fused)", r1f), ("ANCHOR v2", r1)):
                L.append(f"| {k} | {r['auroc'][0]:.3f} | {r['fn']}/{r['npos']} = {r['fnr']:.3f} ({r['ci'][0]:.3f}–{r['ci'][1]:.3f}) | {100 * r['yield']:.0f}% |")
        out = pd.concat([tr.assign(score=oof, fold=tr.cv_fold), cal.assign(score=s_cal_v2, fold=-1), te.assign(score=s_te, fold=-1)])
        out[["patient_id", "split", "fold", "y", "score", "subtype"]].to_csv(ROOT / "preds/ANCHOR_v2.csv", index=False)
    (ROOT / "reports/v2_results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
