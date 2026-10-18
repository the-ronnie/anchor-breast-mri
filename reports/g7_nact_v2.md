# G7: ANCHOR v2 and v2-TN-guard on NACT-Pilot

Pre-registration: [g7_preregistration.md](g7_preregistration.md). v2 refit check vs preds/ANCHOR_v2.csv (cal): 3.3e-16. NACT-Pilot: 46 labelled (41 residual); T1 features for 23, T2 for 16. Thresholds from I-SPY 2 cal, α = 0.1.

## Primary: misses on NACT-Pilot

| Score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared | HR+/HER2- missed | HR+/HER2+ missed | HR-/HER2+ missed | TN missed |
|---|---|---|---|---|---|---|---|
| frozen ANCHOR (fused) | 0/41 = 0.000 (0.000–0.086) | held | 1/5 | 0/21 | 0/8 | 0/5 | 0/7 |
| ANCHOR v2 | 1/41 = 0.024 (0.001–0.129) | held | 3/5 | 0/21 | 0/8 | 1/5 | 0/7 |
| v2-TN-guard | 1/41 = 0.024 (0.001–0.129) | held | 1/5 | 0/21 | 0/8 | 1/5 | 0/7 |

## Cost of the guard (I-SPY 2 cal halves)

v2: mean FNR 0.100, 36% of pCR cleared; v2-TN-guard: 0.094, 31%.

## I-SPY 1 (descriptive: the guard was motivated here)

| Score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared | HR+/HER2- missed | HR+/HER2+ missed | HR-/HER2+ missed | TN missed |
|---|---|---|---|---|---|---|---|
| ANCHOR v2 | 11/82 = 0.134 (0.069–0.227) | held | 20/30 | 0/48 | 1/9 | 3/6 | 7/19 |
| v2-TN-guard | 7/82 = 0.085 (0.035–0.168) | held | 17/30 | 0/48 | 1/9 | 3/6 | 3/19 |

## Staged rule on NACT-Pilot (δ = 0.1, T3 score = v2)

| Cohort | Missed / residual = FNR (95% CI) | % pCR cleared (total) | % pCR cleared at T2 | Patients with a T2 scan |
|---|---|---|---|---|
| NACT-Pilot | 1/41 = 0.024 (0.001–0.129) | 60% | 20% | 16/46 |
