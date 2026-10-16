"""A2 (tabular part): train the tabular / fusion layer for the rule-out decision instead of for log-loss.

At a certified FNR of alpha the threshold is set by the *lowest-scoring* residual-disease patients, and the yield
is the share of pCR patients below it. Log-loss (the frozen models) weights all patients alike. Here a linear model
on the same inputs is trained with a tail-focused pairwise loss (partial AUC in the high-sensitivity region):
    L(w) = mean_{i in P_tail, j in N} log(1 + exp(-(s_i - s_j))) + lam * ||w||^2 ,  s = X w
where P_tail = the q-fraction of residual-disease training patients with the lowest current scores (re-selected
every round, starting from the log-loss solution). Inputs: the transportable ANCHOR-tab-core features + subtype,
optionally + the Siamese deep logit (as in the fused model).
Evaluation exactly as for the frozen models: CRC threshold at alpha = 0.10 on I-SPY 2 cal; 200 cal half-splits;
I-SPY 2 test and I-SPY 1 one-shot. Output: reports/a2_decision_training.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402

CORE = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity",
        "pch_ftv_ml", "pch_ftv_ld_mm", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95",
        "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]
SUBS = ["HR+/HER2-", "HR-/HER2+", "TN"]  # HR+/HER2+ is the reference level, as in baselines_tier1 (drop_first)
ALPHA = 0.10


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def load():
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    f2 = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    deep = pd.read_csv(ROOT / "preds/anchor.csv")[["patient_id", "score"]].rename(columns={"score": "deep"})
    d2 = sp.merge(f2, on="patient_id").merge(deep, on="patient_id", how="left")
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "anchor"]].rename(columns={"anchor": "deep"})
    f1 = pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"})
    d1 = ext.merge(f1, on="patient_id")
    for d in (d2, d1):
        d["log_T0_ftv"], d["log_T3_ftv"] = np.log1p(d.T0_ftv_ml), np.log1p(d.T3_ftv_ml)
        d["deep_logit"] = logit(d.deep)
    return d2, d1


def matrix(d, cols, ref):
    X = d[cols].astype(float).replace([np.inf, -np.inf], np.nan).fillna(ref["med"])
    X = (X - ref["mu"]) / ref["sd"]
    for s in SUBS:
        X[f"sub_{s}"] = (d.subtype == s).astype(float).values
    return np.c_[np.ones(len(X)), X.values]


def fit_tail(X, y, q, lam, w0, rounds=6, tau=1.0, beta=None):
    """beta=None: pure tail-pairwise loss; beta=b: log-loss + b * tail-pairwise loss (stays near the log-loss fit)."""
    w = w0.copy()
    pos, neg = X[y == 1], X[y == 0]
    for _ in range(rounds):
        s_pos = pos @ w
        tail = pos[np.argsort(s_pos)[: max(5, int(q * len(pos)))]]
        D = (tail[:, None, :] - neg[None, :, :]).reshape(-1, X.shape[1])  # pairs (tail residual i, pCR j)

        def f(v):
            m = (D @ v) / tau
            loss = np.logaddexp(0, -m).mean() + lam * (v[1:] @ v[1:])
            g = -(D * (1 / (1 + np.exp(m)))[:, None]).mean(0) / tau
            g[1:] += 2 * lam * v[1:]
            if beta is not None:  # blended: log-loss + beta * tail term
                z = X @ v
                ll = np.logaddexp(0, z).mean() - (y * z).mean()
                gll = X.T @ (1 / (1 + np.exp(-z)) - y) / len(y)
                return ll + beta * loss, gll + beta * g
            return loss, g
        w = minimize(f, w, jac=True, method="L-BFGS-B").x
    return w


def evaluate(s_cal, y_cal, s_test, y_test, s_ext, y_ext, rng):
    lam = crc_threshold(s_cal[y_cal == 1], ALPHA)
    hs = []
    for _ in range(200):
        idx = rng.permutation(len(s_cal)); h = len(s_cal) // 2
        a, b = idx[:h], idx[h:]
        l = crc_threshold(s_cal[a][y_cal[a] == 1], ALPHA); cl = s_cal[b] < l
        hs.append(((cl & (y_cal[b] == 1)).sum() / (y_cal[b] == 1).sum(), (cl & (y_cal[b] == 0)).sum() / (y_cal[b] == 0).sum()))
    hs = np.array(hs)
    out = {"cal_auroc": roc_auc_score(y_cal, s_cal), "half_fnr": hs[:, 0].mean(), "half_yield": hs[:, 1].mean()}
    for nm, s, y in (("test", s_test, y_test), ("ext", s_ext, y_ext)):
        cl = s < lam; fn = int((cl & (y == 1)).sum()); npos = int((y == 1).sum())
        out[f"{nm}_auroc"] = roc_auc_score(y, s)
        out[f"{nm}_fnr"], out[f"{nm}_fnr_ci"] = fn / npos, clopper_pearson(fn, npos)
        out[f"{nm}_yield"] = (cl & (y == 0)).sum() / (y == 0).sum()
    return out


def main():
    d2, d1 = load()
    tr, cal, te = (d2[d2.split == s] for s in ("train", "cal", "test"))
    rows = []
    for fs_name, cols in (("tab-core", CORE), ("tab-core + deep logit", CORE + ["deep_logit"])):
        ref = {"med": tr[cols].astype(float).replace([np.inf, -np.inf], np.nan).median()}
        Xr = tr[cols].astype(float).replace([np.inf, -np.inf], np.nan).fillna(ref["med"])
        ref["mu"], ref["sd"] = Xr.mean(), Xr.std().replace(0, 1)
        X = {k: matrix(v, cols, ref) for k, v in (("tr", tr), ("cal", cal), ("te", te), ("ext", d1))}
        y = {"tr": tr.y.values, "cal": cal.y.values, "te": te.y.values, "ext": d1.y.values.astype(int)}
        bce = LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000, fit_intercept=False).fit(X["tr"], y["tr"])
        w0 = bce.coef_[0]
        variants = [("log-loss (frozen-style)", w0)]
        for q in (0.1, 0.2, 0.3):
            for lam in (0.01, 0.1):
                variants.append((f"tail-pairwise q = {q}, λ = {lam}", fit_tail(X["tr"], y["tr"], q, lam, w0)))
        for q in (0.2, 0.3):
            for beta in (0.1, 0.3, 1.0):
                variants.append((f"log-loss + {beta} × tail (q = {q})", fit_tail(X["tr"], y["tr"], q, 0.01, w0, beta=beta)))
        for vn, w in variants:
            rng = np.random.default_rng(0)  # same half-splits for every variant
            r = evaluate(X["cal"] @ w, y["cal"], X["te"] @ w, y["te"], X["ext"] @ w, y["ext"], rng)
            rows.append({"inputs": fs_name, "objective": vn} | r)
    R = pd.DataFrame(rows)
    L = ["# A2 (tabular / fusion layer): training for the rule-out decision", "",
         "Linear model on the transportable ANCHOR-tab-core inputs (+ the Siamese deep logit), trained either with "
         "log-loss (as the frozen models) or with a tail-focused pairwise loss that ranks the lowest-scoring q-fraction "
         "of residual-disease training patients above the pCR patients. Threshold: CRC at α = 0.10 on I-SPY 2 cal. "
         "Half-split columns: 200 random halves of cal (threshold on one half, evaluated on the other), same splits for all rows.", "",
         "| Inputs | Objective | Cal AUROC | Cal halves: mean FNR | Cal halves: % pCR cleared | Test FNR (95% CI) | Test % pCR | I-SPY 1 FNR (95% CI) | I-SPY 1 % pCR |",
         "|---|---|---|---|---|---|---|---|---|"]
    for _, r in R.iterrows():
        L.append(f"| {r.inputs} | {r.objective} | {r.cal_auroc:.3f} | {r.half_fnr:.3f} | {100 * r.half_yield:.0f}% | "
                 f"{r.test_fnr:.3f} ({r.test_fnr_ci[0]:.2f}–{r.test_fnr_ci[1]:.2f}) | {100 * r.test_yield:.0f}% | "
                 f"{r.ext_fnr:.3f} ({r.ext_fnr_ci[0]:.2f}–{r.ext_fnr_ci[1]:.2f}) | {100 * r.ext_yield:.0f}% |")
    (ROOT / "reports/a2_decision_training.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
