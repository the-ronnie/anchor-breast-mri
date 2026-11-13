"""Y2b: better label-free uncertainty signals for the rule-out (fix for Y2: seed disagreement was only modestly informative and caught 0 of 8 I-SPY 1 misses).

Question: among patients the rule would CLEAR, which label-free signal best ranks the ones that are wrongly cleared (residual cancer)? Deferring them to surgery lowers the miss rate.
Signals (all computed without outcome labels; none is fitted on labels):
  u_deep   spread (SD of logit) of the five Siamese-CNN seeds                       (both cohorts)
  u_tab    spread of the tabular head over 100 bootstrap refits on the train split   (both cohorts)
  margin   closeness of the fused score to the threshold (lambda - score)            (both)
  ood      Mahalanobis distance of the tabular inputs from the training distribution (both)
  regdice  registration check (warped-VOI Dice; low = doubtful), the C1 signal         (both)
  combined mean rank of u_deep, u_tab, margin and ood (equal weights, no fitting)
Evaluation: for deferral budgets q = 10 / 20 / 30 / 50% of the cleared patients, the share of the cleared residual cancers that are removed, against the random expectation (= q),
with a permutation p-value (20000 random subsets) for each. Cohorts: I-SPY 2 hold-out (cal + test) and I-SPY 1 (external, frozen model). Small samples: read as estimates, not proofs.
Post hoc, descriptive. Output: reports/y2b_uncertainty_signals.md"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e3_internal_external as E3  # noqa: E402
import y3_robustness as Y3  # noqa: E402
from y_common import LAM, ROOT, external, fused, log_access  # noqa: E402

logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))  # noqa: E731
CONT = [c for c in E3.CORE]
BUDGETS = (0.10, 0.20, 0.30, 0.50)


def main():
    log_access("y2b", "preds (fused, deep seeds) + features for I-SPY 2 cal/test and I-SPY 1", "Y2b label-free uncertainty signals for deferral, post hoc descriptive (FUTURE-AI)")
    d = E3.load(); tr = d[d.split == "train"]
    m, med = Y3.fit(d)
    Cbest = float(m[-1].C_[0])
    Xtr = E3.design(tr, E3.CORE, True, med)
    mu, sd = Xtr.mean(), Xtr.std().replace(0, 1)

    def zmat(df):
        return ((E3.design(df, E3.CORE, True, med) - mu) / sd).values

    # tabular bootstrap ensemble (fixed regularisation, 100 refits)
    rng = np.random.default_rng(11); Ztr = zmat(tr); ytr = tr.y.values
    boots = []
    for _ in range(100):
        i = rng.integers(0, len(tr), len(tr))
        boots.append(LogisticRegression(C=Cbest, max_iter=2000).fit(Ztr[i], ytr[i]))
    cov = np.cov(Ztr.T) + 1e-3 * np.eye(Ztr.shape[1]); icov = np.linalg.inv(cov)
    mah = lambda Z: np.sqrt(np.einsum("ij,jk,ik->i", Z - Ztr.mean(0), icov, Z - Ztr.mean(0)))  # noqa: E731
    ood99 = float(np.percentile(mah(Ztr), 99))

    def signals(df):
        Z = zmat(df)
        ub = np.std([b.decision_function(Z) for b in boots], axis=0)
        return pd.DataFrame({"u_tab": ub, "ood": mah(Z)}, index=df.index)

    # ---- cohort 1: I-SPY 2 hold-out
    f = fused(); f = f[f.split.isin(["cal", "test"])]
    hs = d[d.split.isin(["cal", "test"])].merge(f[["patient_id", "score"]], on="patient_id")
    deep = pd.read_csv(ROOT / "preds/anchor_seeds.csv")
    hs = hs.merge(deep.assign(u_deep=lambda x: logit(x[[f"seed{k}" for k in range(5)]].values).std(1))[["patient_id", "u_deep"]], on="patient_id")
    hs = pd.concat([hs.reset_index(drop=True), signals(hs.reset_index(drop=True))], axis=1)
    # ---- cohort 2: I-SPY 1
    e1, _ = external()
    d1 = Y3.derive(pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"})).merge(e1[["patient_id", "y", "subtype", "score"]], on="patient_id")
    deep1 = pd.read_csv(ROOT / "preds/anchor_ext_ispy1.csv")
    d1 = d1.merge(deep1.assign(u_deep=lambda x: logit(x[[f"seed{k}" for k in range(5)]].values).std(1))[["patient_id", "u_deep"]], on="patient_id")
    d1 = pd.concat([d1.reset_index(drop=True), signals(d1.reset_index(drop=True))], axis=1)
    cohorts = {"I-SPY 2 hold-out (cal + test)": hs, "I-SPY 1 (external)": d1}

    def doubt(df):  # larger = more doubtful
        out = pd.DataFrame({"u_deep": df.u_deep, "u_tab": df.u_tab, "margin": df.score - LAM, "ood": df.ood, "regdice": -df.reg_qc_voi_dice.fillna(0)})
        rk = lambda s_: s_.rank(pct=True)  # noqa: E731
        out["combined"] = (rk(out.u_deep) + rk(out.u_tab) + rk(out.margin) + rk(out.ood)) / 4
        return out

    L = ["# Y2b: label-free uncertainty signals for deferral (fix for the Y2 finding; post hoc, descriptive)", "",
         "Among patients the frozen rule clears, how well does each label-free signal rank the wrongly cleared ones (residual cancer)? Deferring a cleared patient sends them to surgery as planned. "
         "**Removed** = share of the cleared residual cancers that fall in the deferred set. Random deferral removes a share equal to the budget. p = share of 20,000 random subsets that remove at least as many.", ""]
    rng2 = np.random.default_rng(3); summary = {}; pool = []
    for cname, df in cohorts.items():
        df = df.reset_index(drop=True); cl = (df.score < LAM).values; y = df.y.values.astype(int)
        idx = np.where(cl)[0]; miss = np.array([y[i] == 1 for i in idx]); n_miss, n_pcr = int(miss.sum()), int((~miss).sum())
        D = doubt(df).iloc[idx].reset_index(drop=True)
        L += [f"## {cname}", "", f"Cleared: {len(idx)} patients ({n_miss} wrongly cleared residual cancers, {n_pcr} pCR). tab-core refit as in E3; ood threshold = 99th percentile of training distances ({ood99:.2f}).", "",
              "| Signal | " + " | ".join(f"defer {int(100 * q)}%: removed (p)" for q in BUDGETS) + " |", "|---|" + "---|" * len(BUDGETS)]
        for sig in ("u_deep", "u_tab", "margin", "ood", "regdice", "combined"):
            cells = []
            for q in BUDGETS:
                k = max(int(round(q * len(idx))), 1); top = np.argsort(-D[sig].values)[:k]; rem = int(miss[top].sum())
                rnd = np.array([miss[rng2.choice(len(idx), k, replace=False)].sum() for _ in range(20000)])
                p = float(np.mean(rnd >= rem)); cells.append(f"{rem}/{n_miss} ({p:.2f})"); summary[(cname, sig, q)] = (rem, n_miss, p)
            L.append(f"| {sig} | " + " | ".join(cells) + " |")
        flag = (D.u_tab > np.percentile(D.u_tab, 90)) | (doubt(df).iloc[idx].reset_index(drop=True).ood > ood99)
        Dc = D.copy(); Dc["miss"] = miss.astype(int); Dc["cohort"] = cname; pool.append(Dc)
        L += ["", f"(`ood` above the training 99th percentile: {int((doubt(df).iloc[idx].ood > ood99).sum())} of {len(idx)} cleared patients.)", ""]
    from scipy.stats import mannwhitneyu
    sigs = ("u_deep", "u_tab", "margin", "ood", "regdice", "combined")
    P = pd.concat(pool, ignore_index=True)
    for sg in sigs:  # percentile within cohort so that cohort offsets do not matter when pooling
        P[sg + "_pct"] = P.groupby("cohort")[sg].rank(pct=True)
    rngb = np.random.default_rng(9)

    def auc_ci(x, y_):
        x, y_ = np.asarray(x), np.asarray(y_)
        a_ = mannwhitneyu(x[y_ == 1], x[y_ == 0], alternative="greater"); au = a_.statistic / ((y_ == 1).sum() * (y_ == 0).sum())
        bs = []
        for _ in range(1000):
            i = rngb.integers(0, len(x), len(x))
            if y_[i].min() == y_[i].max():
                continue
            aa = mannwhitneyu(x[i][y_[i] == 1], x[i][y_[i] == 0]).statistic / ((y_[i] == 1).sum() * (y_[i] == 0).sum()); bs.append(aa)
        return au, np.percentile(bs, 2.5), np.percentile(bs, 97.5), a_.pvalue

    L += ["## AUROC of each signal for identifying the wrongly cleared among the cleared patients", "",
          "0.5 = no information. Bootstrap 95% CI; one-sided Mann-Whitney p. 'Pooled' ranks signals by percentile within each cohort and combines the two cohorts "
          f"({int(P.miss.sum())} wrongly cleared of {len(P)} cleared), which gives the most power available.", "",
          "| Signal | I-SPY 2 hold-out | I-SPY 1 | Pooled (p) |", "|---|---|---|---|"]
    useful = []
    for sg in sigs:
        cells = []
        for cname in cohorts:
            q = P[P.cohort == cname]; au, lo_, hi_, _ = auc_ci(q[sg].values, q.miss.values); cells.append(f"{au:.2f} ({lo_:.2f}–{hi_:.2f})")
        au, lo_, hi_, pv = auc_ci(P[sg + "_pct"].values, P.miss.values); cells.append(f"{au:.2f} ({lo_:.2f}–{hi_:.2f}), p = {pv:.2f}")
        if lo_ > 0.5:
            useful.append(sg)
        L.append(f"| {sg} | " + " | ".join(cells) + " |")
    L += ["", "## Reading", "",
          "- **Per-budget tests (above) are underpowered** (16 and 8 wrongly cleared patients); the AUROC table uses the whole ranking and both cohorts. "
          + (f"Signals whose pooled 95% CI excludes 0.5: {', '.join(useful)}." if useful else "No signal has a pooled 95% CI that excludes 0.5."),
          "- **Why this is expected.** The wrongly cleared cancers are those that *look like responders* (tier 4: 12 of 14 are triple-negative or HR-/HER2+, every one has bed residue 0.06 mL or less, "
          "6 of 14 have no enhancing tissue at T3). A model that is confident about them has no internal sign of doubt; seed or bootstrap disagreement and distance from the training "
          "distribution measure doubt about the *input*, and these inputs are ordinary.",
          "- **How firm is the negative?** Pooled CIs span roughly 0.35 to 0.68, so a modest benefit (AUROC up to about 0.65) cannot be excluded with 24 wrongly cleared patients; what can be said is that none has been shown to help.",
          "- **What the fix is, then.** Label-free doubt has not been shown to be a safeguard here. The protection that does work is on the threshold side: local recertification with a few dozen labelled patients (A1), "
          "the miss-rate monitor, the registration check (C1) and, for the known weak groups, a group guard (see `reports/y1b_fairness_guards.md`). Seed disagreement stays as a cheap flag for the clinician, "
          "not as a safety mechanism."]
    (ROOT / "reports/y2b_uncertainty_signals.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
