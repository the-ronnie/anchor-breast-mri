"""Y2c: making the ANCHOR probability usable at a new site (fix for the calibration gap found in Y2; FUTURE-AI Universality 4 'recalibrate locally').

Problem: the raw score is under-confident on I-SPY 2 hold-out data (slope 1.4) and its calibration-in-the-large follows the residual rate of the cohort it was
trained on (0.66); recalibration fitted on I-SPY 2 cal does not transfer to I-SPY 1 (0.73) or NACT-Pilot (0.89).
Candidate fixes, all using frozen scores:
  F0 raw | F1 Platt on I-SPY 2 cal | F2 = F1 with a prevalence shift (needs only the site's AGGREGATE residual rate, no patient-level data)
  F3 local intercept only (cal slope kept) from m labelled local patients | F4 local full Platt (slope + intercept) from m local patients
  F5 = F2 followed by a local intercept update (prevalence shift as the starting point; Bayesian-style: the local data adjust it)
Evaluation of F3-F5: fit on m random I-SPY 1 patients (m = 20, 40, 60, 80), score the rest, 300 repeats. Metrics: Brier, ECE (5 equal-count bins), calibration-in-the-large, slope.
Post hoc, descriptive. Output: reports/y2c_calibration_transfer.md"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
from y2_uncertainty_confidence import calib, logit  # noqa: E402
from y_common import ROOT, external, fused, log_access  # noqa: E402

sig = lambda z: 1 / (1 + np.exp(-z))  # noqa: E731
lo = lambda p: np.log(p / (1 - p))  # noqa: E731


def fit_intercept(z, y, offset):
    """Intercept a (slope fixed at 1 on the offset logit) minimising log loss; weak N(0, 2^2) prior keeps tiny samples stable."""
    nll = lambda a: -np.sum(y * np.log(sig(offset + a)) + (1 - y) * np.log(1 - sig(offset + a))) + a ** 2 / 8
    return float(minimize_scalar(nll, bounds=(-4, 4), method="bounded").x)


def main():
    log_access("y2c", "preds/ANCHOR_fused.csv (cal, test) + ext_ispy1_scores + ext_nact_scores", "Y2c calibration transfer fixes (prevalence shift, local recalibration), post hoc descriptive (FUTURE-AI)")
    f = fused(); e1, e2 = external(); cal = f[f.split == "cal"]; test = f[f.split == "test"]
    lr = LogisticRegression(C=1e6, max_iter=1000).fit(logit(cal.score.values)[:, None], cal.y.values)
    a_c, s_c = float(lr.intercept_[0]), float(lr.coef_[0, 0]); pi_c = float(cal.y.mean())
    ho = f[f.split.isin(["cal", "test"])]   # pooled I-SPY 2 hold-out (never used for training): source map for the EXTERNAL cohorts
    lrp = LogisticRegression(C=1e6, max_iter=1000).fit(logit(ho.score.values)[:, None], ho.y.values)
    a_p, s_p = float(lrp.intercept_[0]), float(lrp.coef_[0, 0]); pi_p = float(ho.y.mean())
    L = ["# Y2c: calibration that transfers to a new site (fix for the Y2 findings; post hoc, descriptive)", "",
         f"Source maps: **cal map** (I-SPY 2 cal, n = {len(cal)}): intercept {a_c:+.2f}, slope {s_c:.2f}, residual rate {pi_c:.2f}; used for the I-SPY 2 test split. "
         f"**Pooled map** (I-SPY 2 cal + test, n = {len(ho)}; neither was used for training): intercept {a_p:+.2f}, slope {s_p:.2f}, residual rate {pi_p:.2f}; used for the external cohorts, which it never saw.", "",
         "## 1. Day 0: no local patient-level data", "",
         "F2 shifts the logit by log-odds(site residual rate) − log-odds(source residual rate): only an **aggregate** rate, which a hospital can supply without sharing patient data.", "",
         "| Cohort | Residual rate | Variant | Brier | ECE | Intercept | Slope |", "|---|---|---|---|---|---|---|"]
    day0 = {}
    for nm, d in (("I-SPY 2 test", test), ("I-SPY 1", e1), ("NACT-Pilot (5 pCR)", e2)):
        z = logit(d.score.values); pi_t = float(d.y.mean())
        a_, s_, pi_s = (a_c, s_c, pi_c) if nm == "I-SPY 2 test" else (a_p, s_p, pi_p)
        for lab, p in (("F0 raw", sig(z)), ("F1 Platt on source map", sig(a_ + s_ * z)), ("F2 source map + prevalence shift", sig(a_ + s_ * z + lo(pi_t) - lo(pi_s)))):
            c = calib(d.y, p); day0[(nm, lab)] = c
            L.append(f"| {nm} (n={c['n']}) | {pi_t:.2f} | {lab} | {c['brier']:.3f} | {c['ece']:.3f} | {c['citl']:+.2f} | {c['slope']:.2f} |")
    # ---- local curve on I-SPY 1
    a_c, s_c, pi_s = a_p, s_p, pi_p   # section 2 uses the pooled map (external site)
    rng = np.random.default_rng(5); ms = (20, 40, 60, 80); R = {}
    z_all, y_all = logit(e1.score.values), e1.y.values.astype(int)
    for m in ms:
        acc = {k: [] for k in ("F0", "F2", "F3", "F4", "F5")}
        for _ in range(300):
            idx = rng.permutation(len(e1)); A, B = idx[:m], idx[m:]
            if y_all[A].min() == y_all[A].max() or y_all[B].min() == y_all[B].max():
                continue
            zb, yb = z_all[B], y_all[B]; za, ya = z_all[A], y_all[A]
            off_cal = a_c + s_c * za
            prev_local = float(ya.mean()); prev_local = min(max(prev_local, 0.05), 0.95)
            f2 = sig(a_c + s_c * zb + lo(prev_local) - lo(pi_s))          # prevalence shift from the m local patients' residual rate
            f3 = sig(a_c + s_c * zb + fit_intercept(za, ya, off_cal))     # local intercept, cal slope
            lr4 = LogisticRegression(C=1.0, max_iter=1000).fit(za[:, None], ya)  # mild L2: stable at small m
            f4 = lr4.predict_proba(zb[:, None])[:, 1]
            off2 = a_c + s_c * za + lo(prev_local) - lo(pi_s)
            f5 = sig(a_c + s_c * zb + lo(prev_local) - lo(pi_s) + fit_intercept(za, ya, off2))
            for k, p in (("F0", sig(zb)), ("F2", f2), ("F3", f3), ("F4", f4), ("F5", f5)):
                c = calib(yb, p); acc[k].append((c["brier"], c["ece"], c["citl"], c["slope"]))
        R[m] = {k: np.mean(v, axis=0) for k, v in acc.items()}
    L += ["", "## 2. After m labelled local patients (I-SPY 1 as the new site; fit on m, evaluate on the rest; mean of 300 repeats)", "",
          "F2 here uses the residual rate of the m local patients. F3 = local intercept (cal slope kept); F4 = local Platt (slope and intercept, mild L2); F5 = F2 plus a local intercept update.", "",
          "| m local patients | Variant | Brier | ECE | Intercept | Slope |", "|---|---|---|---|---|---|"]
    names = {"F0": "F0 raw", "F2": "F2 prevalence from m patients", "F3": "F3 local intercept", "F4": "F4 local Platt", "F5": "F5 prevalence + local intercept"}
    for m in ms:
        for k in ("F0", "F2", "F3", "F4", "F5"):
            b, e, ci, sl = R[m][k]
            L.append(f"| {m if k == 'F0' else ''} | {names[k]} | {b:.3f} | {e:.3f} | {ci:+.2f} | {sl:.2f} |")
    c0 = day0[("I-SPY 1", "F0 raw")]; c1 = day0[("I-SPY 1", "F2 source map + prevalence shift")]; c1b = day0[("I-SPY 1", "F1 Platt on source map")]
    r40, r80 = R[40], R[80]
    L += ["", "## Reading and recommended protocol", "",
          f"- **Day 0 (aggregate residual rate only) does not fix the probability at a new site.** On I-SPY 1 the source map alone is worse than the raw score (Brier {c1b['brier']:.3f} vs {c0['brier']:.3f}, ECE {c1b['ece']:.3f} vs {c0['ece']:.3f}); "
          f"adding the prevalence shift repairs that (Brier {c1['brier']:.3f}, ECE {c1['ece']:.3f}) but only to about the raw level, and the calibration-in-the-large offset remains ({c0['citl']:+.2f} raw, {c1['citl']:+.2f} after). "
          "The offset is larger than the residual-rate difference alone explains, which suggests a case-mix effect (not tested here; see A6 and S2). It leaves the I-SPY 2 test split unchanged and cannot be judged on NACT-Pilot (5 pCR patients).",
          f"- **A small local sample does fix it.** A local intercept update (F3) takes the offset from {r40['F0'][2]:+.2f} to {r40['F3'][2]:+.2f} with m = 40 and {r80['F3'][2]:+.2f} with m = 80, lowers ECE ({r40['F0'][1]:.3f} to {r40['F3'][1]:.3f} at m = 40; "
          f"{r80['F0'][1]:.3f} to {r80['F3'][1]:.3f} at m = 80) and brings the slope from about 1.5–1.9 to {r40['F3'][3]:.1f}–{r80['F3'][3]:.1f}. Brier changes little (about 0.15 throughout): the gain is in calibration, not discrimination. "
          "Local two-parameter Platt (F4) is unstable at m = 20 and no better than F3 up to m = 80, so there is no evidence yet for refitting the slope locally.",
          "- **Protocol.** (1) At day 0 show the **decision band (clear / defer / surgery), not a probability**. (2) After about 40 labelled local patients, apply the pooled I-SPY 2 map with a local intercept update (F3) and show a probability with its stated limits. "
          "(3) Keep updating the intercept as patients accrue and monitor calibration with the same labelled stream as the miss-rate monitor (A1). None of this changes the clearing decision or its 10% target, which is re-set by local recertification (A1).",
          "- **Limits.** One external site with 112 patients; only the aggregate rate and a handful of local patients are used; the pooled map was fitted on 348 patients from one trial network."]
    (ROOT / "reports/y2c_calibration_transfer.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
