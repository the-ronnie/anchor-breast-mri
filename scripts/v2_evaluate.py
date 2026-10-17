"""ANCHOR v2 (pre-registered in reports/v2_preregistration.md): frozen tab-core inputs + T1/T2 trajectory features,
optional B5 deep branch decided on train / cal only; CRC alpha = 0.10 on I-SPY 2 cal.

  python scripts/v2_evaluate.py --check                      # train / cal only: v2-tab vs frozen, deep-branch decision
  python scripts/v2_evaluate.py --unlock --reason "..."      # one logged look at I-SPY 2 test + I-SPY 1 transfer
Inputs: data/derived/features_table.csv, data/derived/long/features/*.json, data/derived_ispy1/features_table.csv,
data/derived_ispy1/long/features/*.json, preds/{anchor,anchor_seq,anchor_t0t3_64,ANCHOR_fused}.csv, ext_ispy1_scores.csv.
Outputs: reports/v2_results.md, preds/ANCHOR_v2.csv, preds/ANCHOR_v2_ext_ispy1.csv
Secondary (pre-registered): joint staged rule (delta = 0.1, B4 T2 model) on I-SPY 2 test and I-SPY 1; per-subtype FNR.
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
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402
from b_longitudinal import fit_lr, joint  # noqa: E402  (B4 T2 model recipe and joint staged rule)

CORE = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity", "pch_ftv_ml",
        "pch_ftv_ld_mm", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean",
        "bed_T3_washout", "T3_ftv_frac_inside_bed"]
TRAJ = ["pch1_ftv_ml", "pch2_ftv_ml", "bed2_resid_ftv_ml", "chg12_persist", "chg23_persist", "chg23_new_frac", "pat3_radial_mean"]
T2COLS = ["log_T0_ftv", "log_T1_ftv", "log_T2_ftv", "pch1_ftv_ml", "pch2_ftv_ml", "T2_ftv_ld_mm", "bed2_resid_ftv_ml",
          "bed2_resid_frac_of_T0_ftv", "bed2_pe_mean", "bed2_ser_mean", "chg12_persist", "pat2_radial_mean"]  # B4 T2 model
ALPHA = 0.10
DELTA = 0.1  # pre-registered staged-rule delta
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]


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


def t2frame(long_dir):
    """T2-model inputs from the four-visit features, built as in b_longitudinal.load()."""
    L = pd.DataFrame([json.loads(p.read_text()) for p in Path(long_dir).glob("*.json")]).rename(columns={"pid": "patient_id"})
    L["patient_id"] = L.patient_id.astype(str)
    for tp in ("T0", "T1", "T2"):
        L[f"log_{tp}_ftv"] = np.log1p(L[f"{tp}_ftv_ml"]) if f"{tp}_ftv_ml" in L else np.nan
    for c in T2COLS + ["T2_ftv_ml"]:
        if c not in L:
            L[c] = np.nan
    return L[["patient_id", "T2_ftv_ml"] + T2COLS].rename(columns={c: f"t2_{c}" for c in T2COLS})


def add_s2(frames, train, cols=tuple(f"t2_{c}" for c in T2COLS)):
    """Fit the B4 T2 model on train patients with a T2 scan; s2 = NaN without T2."""
    f = fit_lr(train.dropna(subset=["T2_ftv_ml"]), list(cols))
    return [d.assign(s2=np.where(d.T2_ftv_ml.notna(), f(d), np.nan)) for d in frames]


def by_subtype(s_cal, y_cal, d, s):
    lam = crc_threshold(s_cal[y_cal == 1], ALPHA)
    out = []
    for g in SUBS:
        m = (d.subtype == g).values
        y, c = d.y.values[m].astype(int), s[m] < lam
        n1, n0 = int((y == 1).sum()), int((y == 0).sum())
        fn = int((c & (y == 1)).sum())
        out.append(f"| {g} | {n1 + n0} | {fn}/{n1} = {fn / n1 if n1 else float('nan'):.3f} | "
                   f"{100 * (c & (y == 0)).sum() / n0 if n0 else float('nan'):.0f}% |")
    return ["| Subtype | n | Missed / residual = FNR | % pCR cleared |", "|---|---|---|---|"] + out


def staged_row(name, cal_f, t_f):
    (_, h, t), = joint(cal_f, t_f, (DELTA,), np.random.default_rng(1))
    lo, hi = clopper_pearson(t["fn"], t["npos"])
    return (f"| {name} | {t['fn']}/{t['npos']} = {t['fnr']:.3f} ({lo:.3f}–{hi:.3f}) | {100 * t['yield']:.0f}% | "
            f"{100 * t['yield_t2']:.0f}% | {int(t_f.s2.notna().sum())}/{len(t_f)} |")


STAGED_HEAD = ["| Cohort | Missed / residual = FNR (95% CI) | % pCR cleared (total) | % pCR cleared at T2 | Patients with a T2 scan |",
               "|---|---|---|---|---|"]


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
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id") \
        .merge(t2frame(ROOT / "data/derived/long/features"), on="patient_id", how="left")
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
    i1p = ROOT / "data/derived_ispy1/long/features"
    if use_deep:  # I-SPY 1 needs the B5 model's scores on the I-SPY 1 four-visit crops (scripts/score_external_long.py)
        ep = ROOT / "preds/anchor_seq_ext_ispy1.csv"
        if ep.exists():
            deep["anchor_seq"] = pd.concat([deep["anchor_seq"], pd.read_csv(ep).set_index("patient_id")[["score"]]])
    final = (lambda d, s_tab: st.predict_proba(np.c_[logit(s_tab), logit(deep["anchor_seq"].score.reindex(d.patient_id).values)])[:, 1]) \
        if use_deep else (lambda d, s_tab: s_tab)
    s_cal_v2 = final(cal, s_cal)
    tr, cal, te = add_s2((tr, cal, te), tr)
    i1 = None
    if i1p.exists():  # I-SPY 1 inputs; labels are attached only under --unlock
        e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "subtype"]]
        i1 = e.merge(merged(ROOT / "data/derived_ispy1/features_table.csv", i1p), on="patient_id") \
            .merge(t2frame(i1p), on="patient_id", how="left")
        (i1,) = add_s2((i1,), tr)
        s_i1 = final(i1, sc(i1))
    h_st = joint(cal.assign(fused=s_cal_v2), cal.assign(fused=s_cal_v2), (DELTA,), np.random.default_rng(1))[0][1]
    L += ["", "## Staged rule and I-SPY 1 inputs (train / cal only)", "",
          f"- B4 T2 model refit here: cal AUROC {roc_auc_score(y_cal[cal.s2.notna()], cal.s2.dropna()):.3f} "
          f"(B4 reported 0.786); {int(cal.s2.notna().sum())}/{len(cal)} cal patients have a T2 scan.",
          f"- Joint staged rule, δ = {DELTA}, T3 score = v2: cal halves mean FNR {h_st['fnr']:.3f}, "
          f"{100 * h_st['yield']:.0f}% of pCR cleared ({100 * h_st['yield_t2']:.0f}% at T2)."]
    if i1 is not None:
        L.append(f"- I-SPY 1: {len(i1)} labelled patients with inputs; v2 score finite for {int(np.isfinite(s_i1).sum())}; "
                 f"T2 scan for {int(i1.s2.notna().sum())}.")
    if use_deep and (i1 is None or not np.isfinite(s_i1).all()):
        L.append("- **I-SPY 1 B5 scores missing: run scripts/score_external_long.py --tag ispy1 before --unlock.**")
    if a.unlock:
        if not a.reason:
            sys.exit("--reason required")
        if use_deep and (i1 is None or not np.isfinite(s_i1).all()):
            sys.exit("v2 includes the deep branch but preds/anchor_seq_ext_ispy1.csv is missing: score I-SPY 1 first")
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
        L += ["", "Per subtype, ANCHOR v2 (I-SPY 2 test):", ""] + by_subtype(s_cal_v2, y_cal, te, s_te)
        L += ["", f"## Staged rule (secondary; joint rule, δ = {DELTA}, T2 model = B4 T2 model, T3 score = v2, λ from I-SPY 2 cal)", ""]
        L += STAGED_HEAD + [staged_row("I-SPY 2 test", cal.assign(fused=s_cal_v2), te.assign(fused=s_te))]
        if i1 is not None:
            lab = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "ANCHOR_fused"]]
            d1 = i1.assign(v2=s_i1).merge(lab, on="patient_id")
            d1["y"] = d1.y.astype(int)
            L.append(staged_row("I-SPY 1", cal.assign(fused=s_cal_v2), d1.assign(fused=d1.v2)))
            r1, r1f = rule(s_cal_v2, y_cal, d1.v2.values, d1.y.values), rule(fz.score.reindex(cal.patient_id).values, y_cal,
                                                                           d1.ANCHOR_fused.values, d1.y.values)
            L += ["", f"## I-SPY 1 transfer ({len(d1)} labelled; T1 / T2 features for {int(d1.pch1_ftv_ml.notna().sum())} / "
                  f"{int(d1.pch2_ftv_ml.notna().sum())})", "", "| Model | AUROC | Missed / residual = FNR (95% CI) | % pCR cleared |", "|---|---|---|---|"]
            for k, r in (("frozen ANCHOR (fused)", r1f), ("ANCHOR v2", r1)):
                L.append(f"| {k} | {r['auroc'][0]:.3f} | {r['fn']}/{r['npos']} = {r['fnr']:.3f} ({r['ci'][0]:.3f}–{r['ci'][1]:.3f}) | {100 * r['yield']:.0f}% |")
            L += ["", "Per subtype, ANCHOR v2 (I-SPY 1):", ""] + by_subtype(s_cal_v2, y_cal, d1, d1.v2.values)
            d1[["patient_id", "y", "v2", "s2", "subtype"]].rename(columns={"v2": "score"}).to_csv(ROOT / "preds/ANCHOR_v2_ext_ispy1.csv", index=False)
        out = pd.concat([tr.assign(score=oof, fold=tr.cv_fold), cal.assign(score=s_cal_v2, fold=-1), te.assign(score=s_te, fold=-1)])
        out[["patient_id", "split", "fold", "y", "score", "subtype"]].to_csv(ROOT / "preds/ANCHOR_v2.csv", index=False)
    (ROOT / "reports/v2_results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
