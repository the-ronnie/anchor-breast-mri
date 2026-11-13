# Y2c: calibration that transfers to a new site (fix for the Y2 findings; post hoc, descriptive)

Source maps: **cal map** (I-SPY 2 cal, n = 173): intercept -0.38, slope 1.20, residual rate 0.66; used for the I-SPY 2 test split. **Pooled map** (I-SPY 2 cal + test, n = 348; neither was used for training): intercept -0.50, slope 1.40, residual rate 0.66; used for the external cohorts, which it never saw.

## 1. Day 0: no local patient-level data

F2 shifts the logit by log-odds(site residual rate) − log-odds(source residual rate): only an **aggregate** rate, which a hospital can supply without sharing patient data.

| Cohort | Residual rate | Variant | Brier | ECE | Intercept | Slope |
|---|---|---|---|---|---|---|
| I-SPY 2 test (n=175) | 0.66 | F0 raw | 0.159 | 0.084 | -0.20 | 1.65 |
| I-SPY 2 test (n=175) | 0.66 | F1 Platt on source map | 0.152 | 0.058 | +0.04 | 1.37 |
| I-SPY 2 test (n=175) | 0.66 | F2 source map + prevalence shift | 0.152 | 0.058 | +0.05 | 1.37 |
| I-SPY 1 (n=112) | 0.73 | F0 raw | 0.150 | 0.097 | +0.45 | 1.47 |
| I-SPY 1 (n=112) | 0.73 | F1 Platt on source map | 0.160 | 0.131 | +0.83 | 1.05 |
| I-SPY 1 (n=112) | 0.73 | F2 source map + prevalence shift | 0.147 | 0.073 | +0.48 | 1.05 |
| NACT-Pilot (5 pCR) (n=46) | 0.89 | F0 raw | 0.063 | 0.069 | +0.56 | 4.13 |
| NACT-Pilot (5 pCR) (n=46) | 0.89 | F1 Platt on source map | 0.060 | 0.061 | +0.67 | 2.94 |
| NACT-Pilot (5 pCR) (n=46) | 0.89 | F2 source map + prevalence shift | 0.069 | 0.060 | -0.78 | 2.94 |

## 2. After m labelled local patients (I-SPY 1 as the new site; fit on m, evaluate on the rest; mean of 300 repeats)

F2 here uses the residual rate of the m local patients. F3 = local intercept (cal slope kept); F4 = local Platt (slope and intercept, mild L2); F5 = F2 plus a local intercept update.

| m local patients | Variant | Brier | ECE | Intercept | Slope |
|---|---|---|---|---|---|
| 20 | F0 raw | 0.150 | 0.097 | +0.46 | 1.48 |
|  | F2 prevalence from m patients | 0.158 | 0.114 | +0.46 | 1.06 |
|  | F3 local intercept | 0.154 | 0.093 | +0.05 | 1.06 |
|  | F4 local Platt | 0.162 | 0.120 | -0.01 | 4.03 |
|  | F5 prevalence + local intercept | 0.155 | 0.097 | +0.01 | 1.06 |
| 40 | F0 raw | 0.151 | 0.108 | +0.46 | 1.51 |
|  | F2 prevalence from m patients | 0.154 | 0.105 | +0.47 | 1.08 |
|  | F3 local intercept | 0.151 | 0.089 | +0.04 | 1.08 |
|  | F4 local Platt | 0.155 | 0.104 | +0.02 | 1.38 |
|  | F5 prevalence + local intercept | 0.151 | 0.089 | +0.02 | 1.08 |
| 60 | F0 raw | 0.151 | 0.117 | +0.48 | 1.58 |
|  | F2 prevalence from m patients | 0.152 | 0.111 | +0.52 | 1.12 |
|  | F3 local intercept | 0.148 | 0.091 | +0.07 | 1.12 |
|  | F4 local Platt | 0.151 | 0.102 | +0.06 | 1.35 |
|  | F5 prevalence + local intercept | 0.148 | 0.091 | +0.06 | 1.12 |
| 80 | F0 raw | 0.150 | 0.140 | +0.54 | 1.88 |
|  | F2 prevalence from m patients | 0.151 | 0.134 | +0.58 | 1.34 |
|  | F3 local intercept | 0.146 | 0.118 | +0.12 | 1.34 |
|  | F4 local Platt | 0.149 | 0.126 | +0.12 | 1.56 |
|  | F5 prevalence + local intercept | 0.147 | 0.118 | +0.11 | 1.34 |

## Reading and recommended protocol

- **Day 0 (aggregate residual rate only) does not fix the probability at a new site.** On I-SPY 1 the source map alone is worse than the raw score (Brier 0.160 vs 0.150, ECE 0.131 vs 0.097); adding the prevalence shift repairs that (Brier 0.147, ECE 0.073) but only to about the raw level, and the calibration-in-the-large offset remains (+0.45 raw, +0.48 after). The offset is larger than the residual-rate difference alone explains, which suggests a case-mix effect (not tested here; see A6 and S2). It leaves the I-SPY 2 test split unchanged and cannot be judged on NACT-Pilot (5 pCR patients).
- **A small local sample does fix it.** A local intercept update (F3) takes the offset from +0.46 to +0.04 with m = 40 and +0.12 with m = 80, lowers ECE (0.108 to 0.089 at m = 40; 0.140 to 0.118 at m = 80) and brings the slope from about 1.5–1.9 to 1.1–1.3. Brier changes little (about 0.15 throughout): the gain is in calibration, not discrimination. Local two-parameter Platt (F4) is unstable at m = 20 and no better than F3 up to m = 80, so there is no evidence yet for refitting the slope locally.
- **Protocol.** (1) At day 0 show the **decision band (clear / defer / surgery), not a probability**. (2) After about 40 labelled local patients, apply the pooled I-SPY 2 map with a local intercept update (F3) and show a probability with its stated limits. (3) Keep updating the intercept as patients accrue and monitor calibration with the same labelled stream as the miss-rate monitor (A1). None of this changes the clearing decision or its 10% target, which is re-set by local recertification (A1).
- **Limits.** One external site with 112 patients; only the aggregate rate and a handful of local patients are used; the pooled map was fitted on 348 patients from one trial network.
