# F1: statistics pack

Uses predictions already unlocked (frozen ANCHOR, ANCHOR v2); thresholds from I-SPY 2 cal (CRC α = 0.10 unless stated).

## 1. ANCHOR v2 vs frozen ANCHOR (paired)

| Cohort | Outcome | v2 only | frozen only | Exact McNemar p | Difference v2 − frozen (paired bootstrap 95% CI) |
|---|---|---|---|---|---|
| I-SPY 2 test | pCR cleared | 11 | 5 | 0.210 | +10.0 points (-3.3 to +23.3) |
| I-SPY 2 test | residual missed | 3 | 2 | 1.000 | +0.9 points (-2.6 to +4.3) |
| I-SPY 1 | pCR cleared | 5 | 3 | 0.727 | +6.7 points (-13.3 to +23.3) |
| I-SPY 1 | residual missed | 5 | 2 | 0.453 | +3.7 points (-2.4 to +9.8) |

## 2. Calibration

| Cohort | Model | n | Observed residual rate | Mean predicted | Calibration intercept | Slope | Brier |
|---|---|---|---|---|---|---|---|
| I-SPY 2 test | fused | 175 | 0.66 | 0.69 | -0.63 | 1.65 | 0.159 |
| I-SPY 2 test | v2 | 175 | 0.66 | 0.67 | -0.30 | 1.43 | 0.156 |
| I-SPY 1 | fused | 112 | 0.73 | 0.65 | 0.31 | 1.47 | 0.150 |
| I-SPY 1 | v2 | 112 | 0.73 | 0.61 | 0.71 | 1.28 | 0.156 |
| NACT-Pilot | fused | 46 | 0.89 | 0.84 | -1.66 | 4.13 | 0.063 |

## 3. Operating curves (threshold from I-SPY 2 cal at each α)

| α | I-SPY 2 test fused: FNR / % pCR | I-SPY 2 test v2: FNR / % pCR | I-SPY 1 fused: FNR / % pCR | I-SPY 1 v2: FNR / % pCR | NACT fused: FNR |
|---|---|---|---|---|---|
| 0.02 | 0.017 / 15% | 0.017 / 17% | 0.049 / 13% | 0.049 / 40% | 0.000 |
| 0.05 | 0.043 / 27% | 0.026 / 22% | 0.073 / 33% | 0.073 / 47% | 0.000 |
| 0.08 | 0.052 / 32% | 0.061 / 35% | 0.085 / 53% | 0.110 / 60% | 0.000 |
| 0.10 | 0.052 / 32% | 0.061 / 42% | 0.098 / 60% | 0.134 / 67% | 0.000 |
| 0.12 | 0.104 / 57% | 0.070 / 47% | 0.159 / 67% | 0.146 / 73% | 0.000 |
| 0.15 | 0.104 / 65% | 0.104 / 52% | 0.195 / 77% | 0.207 / 77% | 0.000 |
| 0.20 | 0.157 / 75% | 0.148 / 65% | 0.329 / 87% | 0.280 / 80% | 0.049 |

## 4. How precise can a subgroup FNR be?

Clopper–Pearson 95% upper bound when exactly 10% of n residual cases are missed:

| n residual cases | 10 | 20 | 30 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|---|---|
| upper bound | 0.45 | 0.32 | 0.27 | 0.22 | 0.18 | 0.15 | 0.13 |

To show FNR ≤ 0.20 needs ≈ 62 residual cases in a subgroup; ≤ 0.15 needs ≈ 185.

Residual cases per subtype:

| Subtype | I-SPY 2 cal | I-SPY 2 test | I-SPY 1 | NACT-Pilot |
|---|---|---|---|---|
| HR+/HER2- | 56 | 56 | 48 | 21 |
| HR+/HER2+ | 17 | 18 | 9 | 8 |
| HR-/HER2+ | 5 | 5 | 6 | 5 |
| TN | 36 | 36 | 19 | 7 |

So every per-subtype FNR in this project is descriptive: no subgroup reaches the size needed for a 0.15 bound, and the HER2+ subgroups are an order of magnitude short.

![calibration](fig_f1_calibration.png)
![alpha](fig_f1_alpha.png)
