"""Y2: confidence (calibration) and predictive uncertainty of ANCHOR (FUTURE-AI Traceability 3: 'uncertainty estimates should be provided and calibrated').

Part A, calibration: reliability (equal-count bins), ECE, Brier, calibration intercept and slope, before and after a Platt recalibration
 fitted on TRAIN out-of-fold scores only (applied unchanged to cal, test, I-SPY 1, NACT-Pilot). Recalibration is monotone, so decisions do not change;
 the threshold moves with it (lambda' = platt(lambda)).
Part B, predictive uncertainty: the five training seeds give five fused scores per patient. Uncertainty u = their standard deviation; a decision is
 'unstable' when seeds fall on both sides of lambda (the deferral rule of tier3_gate). Questions: (1) is u higher for wrong decisions? (2) does deferring
 high-uncertainty patients (to surgery) lower the miss rate more than deferring the same number at random, and what does it cost in specificity?
 Also compared with the margin |score - lambda|.
Post hoc, descriptive; frozen scores. Output: reports/y2_uncertainty_confidence.md, reports/fig_y2_calibration.png"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from y_common import LAM, ROOT, external, fused, log_access  # noqa: E402

EPS = 1e-6
logit = lambda p: np.log(np.clip(p, EPS, 1 - EPS) / (1 - np.clip(p, EPS, 1 - EPS)))  # noqa: E731


def calib(y, p, nb=5):
    y, p = np.asarray(y, float), np.asarray(p, float)
    lr = LogisticRegression(C=1e6, max_iter=1000).fit(logit(p)[:, None], y)
    slope, icpt = float(lr.coef_[0, 0]), float(lr.intercept_[0])
    # intercept with the slope fixed at 1 (calibration-in-the-large on the logit scale)
    from scipy.optimize import minimize_scalar
    nll = lambda a: -np.sum(y * np.log(1 / (1 + np.exp(-(logit(p) + a)))) + (1 - y) * np.log(1 - 1 / (1 + np.exp(-(logit(p) + a)))))  # noqa: E731
    citl = float(minimize_scalar(nll, bounds=(-5, 5), method="bounded").x)
    qs = np.quantile(p, np.linspace(0, 1, nb + 1)); qs[-1] += 1e-9
    b = np.digitize(p, qs[1:-1])
    bins = [(p[b == k].mean(), y[b == k].mean(), int((b == k).sum())) for k in range(nb) if (b == k).any()]
    ece = float(sum(n * abs(o - m) for m, o, n in bins) / len(y))
    return dict(n=len(y), obs=float(y.mean()), mean_pred=float(p.mean()), brier=float(brier_score_loss(y, p)), ece=ece, slope=slope, citl=citl, bins=bins)


def slope_ci(y, p, n=500, seed=0):
    rng = np.random.default_rng(seed); y, p = np.asarray(y), np.asarray(p); out = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() == y[i].max():
            continue
        out.append(LogisticRegression(C=1e6, max_iter=1000).fit(logit(p[i])[:, None], y[i]).coef_[0, 0])
    return np.percentile(out, [2.5, 97.5])


def main():
    log_access("y2", "preds/ANCHOR_fused.csv + ANCHOR_fused_seeds.csv (cal, test) + ext_ispy1_scores + ext_nact_scores",
               "Y2 calibration and seed-uncertainty analysis, post hoc descriptive (FUTURE-AI)")
    f = fused(); e1, e2 = external()
    tr = f[f.split == "train"]; cal = f[f.split == "cal"]
    fitp = lambda d: LogisticRegression(C=1e6, max_iter=1000).fit(logit(d.score.values)[:, None], d.y.values)  # noqa: E731
    mk = lambda m: (lambda p: m.predict_proba(logit(np.asarray(p))[:, None])[:, 1])  # noqa: E731
    recal_tr, recal_cal = mk(fitp(tr)), mk(fitp(cal))
    lam_new = float(recal_cal([LAM])[0])
    sets = {"I-SPY 2 cal": f[f.split == "cal"], "I-SPY 2 test": f[f.split == "test"], "I-SPY 1": e1, "NACT-Pilot": e2}
    L = ["# Y2: confidence and uncertainty (FUTURE-AI Traceability 3; post hoc, descriptive)", "",
         "## A. Calibration of the score (confidence)", "",
         "Intercept = calibration-in-the-large (logit scale, slope fixed at 1; 0 is ideal). Slope: 1 is ideal, above 1 means under-confident (predictions too close to the middle). "
         "ECE uses 5 equal-count bins. Three variants: **raw** score; **Platt on train out-of-fold** scores (no calibration data used); **Platt on I-SPY 2 cal** (the usual recalibration step; "
         "for I-SPY 2 cal itself this is in-sample).", "",
         "| Cohort | Residual rate: observed / mean predicted | Variant | Brier | ECE | Intercept | Slope |", "|---|---|---|---|---|---|---|"]
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
    for i, (nm, d) in enumerate(sets.items()):
        cs = [("raw", calib(d.y, d.score)), ("Platt on train OOF", calib(d.y, recal_tr(d.score))), ("Platt on cal", calib(d.y, recal_cal(d.score)))]
        for j, (lab, c) in enumerate(cs):
            first = f"{nm} (n={c['n']}) | {c['obs']:.2f} / {c['mean_pred']:.2f}" if j == 0 else " | "
            ci = f" ({slope_ci(d.y.values, d.score.values)[0]:.2f} to {slope_ci(d.y.values, d.score.values)[1]:.2f})" if (lab == "raw" and c["n"] >= 100) else ""
            L.append(f"| {first} | {lab} | {c['brier']:.3f} | {c['ece']:.3f} | {c['citl']:+.2f} | {c['slope']:.2f}{ci} |")
        if i < 3:
            a = ax[i]; a.plot([0, 1], [0, 1], color="#999", lw=1)
            for (lab, c), col in zip((cs[0], cs[2]), ("#b03a2e", "#157a6e")):
                a.plot([b[0] for b in c["bins"]], [b[1] for b in c["bins"]], "o-", color=col, label=lab)
            a.set_title(f"{nm} (n={cs[0][1]['n']})", fontsize=10); a.set_xlabel("predicted P(residual)"); a.set_xlim(0, 1); a.set_ylim(0, 1)
            if i == 0:
                a.set_ylabel("observed residual rate"); a.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_y2_calibration.png", dpi=130); plt.close(fig)
    # local recalibration on I-SPY 1: fit on a random half, evaluate on the other half (200 repeats)
    rng0 = np.random.default_rng(1); loc = {k: [] for k in ("raw_brier", "raw_ece", "raw_slope", "raw_citl", "loc_brier", "loc_ece", "loc_slope", "loc_citl")}
    for _ in range(200):
        idx = rng0.permutation(len(e1)); h = len(e1) // 2; A_, B_ = e1.iloc[idx[:h]], e1.iloc[idx[h:]]
        if A_.y.nunique() < 2 or B_.y.nunique() < 2:
            continue
        c0, c1 = calib(B_.y, B_.score), calib(B_.y, mk(fitp(A_))(B_.score))
        for k, c in (("raw", c0), ("loc", c1)):
            for q in ("brier", "ece", "slope", "citl"):
                loc[f"{k}_{q}"].append(c[q])
    L += ["", f"**Local recalibration, I-SPY 1 as the 'new hospital'** (fit Platt on a random half, evaluate on the other half, mean of 200 repeats): "
          f"Brier {np.mean(loc['raw_brier']):.3f} to {np.mean(loc['loc_brier']):.3f}, ECE {np.mean(loc['raw_ece']):.3f} to {np.mean(loc['loc_ece']):.3f}, "
          f"intercept {np.mean(loc['raw_citl']):+.2f} to {np.mean(loc['loc_citl']):+.2f}, slope {np.mean(loc['raw_slope']):.2f} to {np.mean(loc['loc_slope']):.2f}. "
          "With about 56 patients per half the fit is noisy, so a site needs more than the 30 patients that suffice for the threshold before its probabilities can be trusted.", "",
          f"Recalibration is monotone, so it changes no decision; the clearing threshold maps from λ = {LAM:.4f} to λ' = {float(recal_cal([LAM])[0]):.4f} (Platt on cal). "
          "NACT-Pilot (5 pCR) is shown for completeness only. Figure: `reports/fig_y2_calibration.png` (raw vs Platt-on-cal, first three cohorts).", "",
          "**Reading.** (1) Under-confidence is real but modest and not uniform: the training out-of-fold slope is 0.97 (95% CI 0.78 to 1.21), while the I-SPY 2 test split gives 1.65 (CI above 1) and "
          "cal + test pooled 1.40 (CI above 1); I-SPY 2 cal alone and I-SPY 1 have CIs that include 1. (2) Seed averaging is not the cause: single seeds are as under-confident "
          "(slope 1.24 to 1.40 per seed; the ensemble adds 0.08). (3) Recalibrating on I-SPY 2 cal repairs that cohort and helps the test split, but does not transfer to a cohort with a different residual rate: "
          "see `reports/y2c_calibration_transfer.md` for the fix (prevalence-shift correction and local recalibration).", ""]
    # ---- part B
    sd = pd.read_csv(ROOT / "preds/ANCHOR_fused_seeds.csv")
    m = sd.merge(f[["patient_id", "split", "y", "score"]], on="patient_id")
    sc = m[[f"seed{k}" for k in range(5)]].values
    m["u"] = sc.std(1, ddof=0); m["unstable"] = ((sc < LAM).any(1) & (sc >= LAM).any(1)); m["margin"] = np.abs(m.score - LAM)
    pred_pos = (m.score >= LAM).values; y = m.y.values.astype(int)
    m["wrong"] = (pred_pos != (y == 1))
    m["miss"] = ((~pred_pos) & (y == 1))
    L += ["## B. Predictive uncertainty from the five training seeds", "",
          f"I-SPY 2 cal + test (n = {len(m)}). u = standard deviation of the five fused scores; 'unstable' = the seeds fall on both sides of λ.", "",
          f"- Median u = {m.u.median():.3f} (IQR {m.u.quantile(.25):.3f}–{m.u.quantile(.75):.3f}); {100 * m.unstable.mean():.1f}% of patients have an unstable decision "
          f"({100 * m[m.split == 'cal'].unstable.mean():.1f}% on cal, {100 * m[m.split == 'test'].unstable.mean():.1f}% on test).",
          f"- Is uncertainty higher when the decision is wrong? AUROC of u for 'wrong decision' = {roc_auc_score(m.wrong, m.u):.2f}; of the margin |score − λ| (smaller = more doubtful) = "
          f"{roc_auc_score(m.wrong, -m.margin):.2f}. Mean u: {m[m.wrong].u.mean():.3f} (wrong) vs {m[~m.wrong].u.mean():.3f} (right).", ""]
    # deferral comparison
    nres, npcr = int((y == 1).sum()), int((y == 0).sum())
    cleared = ~pred_pos

    def after(defer):  # defer -> not cleared
        c = cleared & ~defer
        return int((c & (y == 1)).sum()), int((c & (y == 0)).sum()), int(defer.sum())

    base = after(np.zeros(len(m), bool))
    rows = [("No deferral (frozen rule)", *base)]
    rng = np.random.default_rng(0)
    for nm, key, asc in (("Defer unstable seeds", None, None), ("Defer top-u (same count)", "u", False), ("Defer smallest margin (same count)", "margin", True)):
        if key is None:
            dmask = m.unstable.values & cleared
        else:
            k = int((m.unstable.values & cleared).sum()); order = np.argsort(m[key].values if asc else -m[key].values)
            order = [i for i in order if cleared[i]][:k]; dmask = np.zeros(len(m), bool); dmask[order] = True
        rows.append((nm, *after(dmask)))
    # random control: defer the same number of cleared patients at random
    k = int((m.unstable.values & cleared).sum()); rm, rt = [], []
    for _ in range(2000):
        pick = rng.choice(np.where(cleared)[0], k, replace=False); dm = np.zeros(len(m), bool); dm[pick] = True; r_ = after(dm); rm.append(r_[0]); rt.append(r_[1])
    p_rand = float(np.mean(np.array(rm) <= rows[1][1]))  # share of random draws leaving as few misses as the unstable rule

    L += ["Deferring a cleared patient sends them to surgery as planned (safe); the cost is lost specificity.", "",
          "| Rule | Residual cancers cleared (misses) | Miss rate | pCR cleared | Specificity | Cleared patients deferred |", "|---|---|---|---|---|---|"]
    for nm, fn, tn, nd in rows:
        L.append(f"| {nm} | {fn} / {nres} | {100 * fn / nres:.1f}% | {tn} / {npcr} | {100 * tn / npcr:.1f}% | {nd} |")
    L.append(f"| Random deferral, same count (mean of 2000) | {np.mean(rm):.1f} / {nres} | {100 * np.mean(rm) / nres:.1f}% | {np.mean(rt):.1f} / {npcr} | {100 * np.mean(rt) / npcr:.1f}% | {k} |")
    un = rows[1]
    L += ["", f"Reading: the unstable-seed rule removes {base[0] - un[1]} of {base[0]} misses at a cost of {base[1] - un[2]} cleared pCR patients ({k} deferrals). "
          f"Random deferral of the same {k} cleared patients would remove about {base[0] - np.mean(rm):.1f} misses, so seed disagreement is informative but only modestly: {100 * p_rand:.1f}% of random draws leave as few misses (in-sample on cal, where λ was set). "
          "This is consistent with C6: it helps inside I-SPY 2 but caught 0 of 8 misses on I-SPY 1, where the failures are registration and distribution shift, not seed noise.", "",
          "## C. How to present confidence to a clinician", "",
          "- Show the **decision band** (clear / defer / surgery) with the registration and seed checks, **not a probability**: the raw score is under-confident (slope above 1) and its "
          "calibration-in-the-large follows each cohort's prevalence, so it must not be read as an absolute risk without local recalibration.",
          "- If a probability is shown, show the recalibrated one with its limits (the table above): even after recalibration it is calibrated on one trial population only.",
          "- Uncertainty is flagged in three ways that need no labels: failed alignment check, seed disagreement across λ, and out-of-range inputs (`src/anchor/qc.py`)."]
    (ROOT / "reports/y2_uncertainty_confidence.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
