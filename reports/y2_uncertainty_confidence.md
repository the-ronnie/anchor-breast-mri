# Y2: confidence and uncertainty (FUTURE-AI Traceability 3; post hoc, descriptive)

## A. Calibration of the score (confidence)

Intercept = calibration-in-the-large (logit scale, slope fixed at 1; 0 is ideal). Slope: 1 is ideal, above 1 means under-confident (predictions too close to the middle). ECE uses 5 equal-count bins. Three variants: **raw** score; **Platt on train out-of-fold** scores (no calibration data used); **Platt on I-SPY 2 cal** (the usual recalibration step; for I-SPY 2 cal itself this is in-sample).

| Cohort | Residual rate: observed / mean predicted | Variant | Brier | ECE | Intercept | Slope |
|---|---|---|---|---|---|---|
| I-SPY 2 cal (n=173) | 0.66 / 0.70 | raw | 0.178 | 0.060 | -0.23 | 1.20 (0.81 to 1.79) |
|  |  | Platt on train OOF | 0.178 | 0.061 | -0.22 | 1.24 |
|  |  | Platt on cal | 0.174 | 0.035 | +0.00 | 1.00 |
| I-SPY 2 test (n=175) | 0.66 / 0.69 | raw | 0.159 | 0.084 | -0.20 | 1.65 (1.20 to 2.34) |
|  |  | Platt on train OOF | 0.160 | 0.088 | -0.19 | 1.70 |
|  |  | Platt on cal | 0.152 | 0.058 | +0.04 | 1.37 |
| I-SPY 1 (n=112) | 0.73 / 0.65 | raw | 0.150 | 0.097 | +0.45 | 1.47 (0.93 to 2.55) |
|  |  | Platt on train OOF | 0.151 | 0.100 | +0.45 | 1.51 |
|  |  | Platt on cal | 0.159 | 0.129 | +0.77 | 1.22 |
| NACT-Pilot (n=46) | 0.89 / 0.84 | raw | 0.063 | 0.069 | +0.56 | 4.13 |
|  |  | Platt on train OOF | 0.064 | 0.072 | +0.58 | 4.25 |
|  |  | Platt on cal | 0.063 | 0.072 | +0.74 | 3.44 |

**Local recalibration, I-SPY 1 as the 'new hospital'** (fit Platt on a random half, evaluate on the other half, mean of 200 repeats): Brier 0.149 to 0.152, ECE 0.119 to 0.106, intercept +0.48 to +0.07, slope 1.58 to 1.17. With about 56 patients per half the fit is noisy, so a site needs more than the 30 patients that suffice for the threshold before its probabilities can be trusted.

Recalibration is monotone, so it changes no decision; the clearing threshold maps from λ = 0.4764 to λ' = 0.3788 (Platt on cal). NACT-Pilot (5 pCR) is shown for completeness only. Figure: `reports/fig_y2_calibration.png` (raw vs Platt-on-cal, first three cohorts).

**Reading.** (1) Under-confidence is real but modest and not uniform: the training out-of-fold slope is 0.97 (95% CI 0.78 to 1.21), while the I-SPY 2 test split gives 1.65 (CI above 1) and cal + test pooled 1.40 (CI above 1); I-SPY 2 cal alone and I-SPY 1 have CIs that include 1. (2) Seed averaging is not the cause: single seeds are as under-confident (slope 1.24 to 1.40 per seed; the ensemble adds 0.08). (3) Recalibrating on I-SPY 2 cal repairs that cohort and helps the test split, but does not transfer to a cohort with a different residual rate: see `reports/y2c_calibration_transfer.md` for the fix (prevalence-shift correction and local recalibration).

## B. Predictive uncertainty from the five training seeds

I-SPY 2 cal + test (n = 348). u = standard deviation of the five fused scores; 'unstable' = the seeds fall on both sides of λ.

- Median u = 0.031 (IQR 0.016–0.050); 16.1% of patients have an unstable decision (14.5% on cal, 17.7% on test).
- Is uncertainty higher when the decision is wrong? AUROC of u for 'wrong decision' = 0.73; of the margin |score − λ| (smaller = more doubtful) = 0.76. Mean u: 0.049 (wrong) vs 0.030 (right).

Deferring a cleared patient sends them to surgery as planned (safe); the cost is lost specificity.

| Rule | Residual cancers cleared (misses) | Miss rate | pCR cleared | Specificity | Cleared patients deferred |
|---|---|---|---|---|---|
| No deferral (frozen rule) | 16 / 229 | 7.0% | 38 / 119 | 31.9% | 0 |
| Defer unstable seeds | 7 / 229 | 3.1% | 23 / 119 | 19.3% | 24 |
| Defer top-u (same count) | 7 / 229 | 3.1% | 23 / 119 | 19.3% | 24 |
| Defer smallest margin (same count) | 8 / 229 | 3.5% | 22 / 119 | 18.5% | 24 |
| Random deferral, same count (mean of 2000) | 8.9 / 229 | 3.9% | 21.1 / 119 | 17.7% | 24 |

Reading: the unstable-seed rule removes 9 of 16 misses at a cost of 15 cleared pCR patients (24 deferrals). Random deferral of the same 24 cleared patients would remove about 7.1 misses, so seed disagreement is informative but only modestly: 20.8% of random draws leave as few misses (in-sample on cal, where λ was set). This is consistent with C6: it helps inside I-SPY 2 but caught 0 of 8 misses on I-SPY 1, where the failures are registration and distribution shift, not seed noise.

## C. How to present confidence to a clinician

- Show the **decision band** (clear / defer / surgery) with the registration and seed checks, **not a probability**: the raw score is under-confident (slope above 1) and its calibration-in-the-large follows each cohort's prevalence, so it must not be read as an absolute risk without local recalibration.
- If a probability is shown, show the recalibrated one with its limits (the table above): even after recalibration it is calibrated on one trial population only.
- Uncertainty is flagged in three ways that need no labels: failed alignment check, seed disagreement across λ, and out-of-range inputs (`src/anchor/qc.py`).
