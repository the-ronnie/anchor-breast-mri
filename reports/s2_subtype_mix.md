# S2: subtype mix and the certified threshold

Pre-registration: [s2_preregistration.md](s2_preregistration.md). Calibration pool: I-SPY 2 cal + train out-of-fold scores (no test data). α = 0.10.

P(residual | subtype) in I-SPY 2: HR+/HER2- 0.83, HR+/HER2+ 0.63, HR-/HER2+ 0.33, TN 0.57.

## ANCHOR_fused: simulation (500 halves of the pool; cells = mean target FNR / % pCR cleared)

| Target mix | ρ needed | pooled | mix-weighted | robust ρ=1.5 | robust ρ=2.0 | robust ρ=3.0 |
|---|---|---|---|---|---|---|
| I-SPY 2 mix | 1.01 | 0.097 / 34% | 0.095 / 34% | 0.066 / 27% | 0.050 / 23% | 0.039 / 19% |
| TN ×2 | 1.52 | **0.111** / 34% | 0.094 / 30% | 0.078 / 26% | 0.058 / 22% | 0.045 / 17% |
| HER2+ ×2 | 1.69 | **0.114** / 38% | 0.092 / 34% | 0.075 / 31% | 0.059 / 28% | 0.046 / 23% |
| TN and HER2+ ×1.5 | 1.21 | **0.112** / 36% | 0.094 / 32% | 0.077 / 29% | 0.059 / 25% | 0.045 / 20% |
| HR+/HER2− ×1.5 | 1.20 | 0.081 / 32% | 0.095 / 36% | 0.054 / 25% | 0.041 / 21% | 0.032 / 17% |
| Indian mix (illustrative) | 1.82 | 0.100 / 39% | 0.092 / 37% | 0.069 / 32% | 0.055 / 29% | 0.044 / 25% |

Bold = mean target FNR above α. ρ needed = largest ratio of the target residual-subtype share to the pool's.

### ANCHOR_fused on I-SPY 1 (n = 112)

Residual-subtype share, pool vs label-free estimate vs actual: HR+/HER2- 0.49 / 0.59 / 0.59; HR+/HER2+ 0.15 / 0.12 / 0.11; HR-/HER2+ 0.04 / 0.06 / 0.07; TN 0.31 / 0.24 / 0.23.

| Threshold | λ | Missed / residual = FNR (95% CI) | % pCR cleared | HR+/HER2- missed | HR+/HER2+ missed | HR-/HER2+ missed | TN missed |
|---|---|---|---|---|---|---|---|
| pooled CRC (cal + OOF) | 0.442 | 6/82 = 0.073 (0.027–0.152) | 50% | 1/48 | 0/9 | 3/6 | 2/19 |
| mix-weighted (label-free) | 0.462 | 7/82 = 0.085 (0.035–0.168) | 53% | 1/48 | 0/9 | 3/6 | 3/19 |
| mix-robust ρ = 1.5 | 0.407 | 6/82 = 0.073 (0.027–0.152) | 30% | 1/48 | 0/9 | 3/6 | 2/19 |
| mix-robust ρ = 2.0 | 0.380 | 4/82 = 0.049 (0.013–0.120) | 23% | 0/48 | 0/9 | 3/6 | 1/19 |
| mix-robust ρ = 3.0 | 0.359 | 4/82 = 0.049 (0.013–0.120) | 13% | 0/48 | 0/9 | 3/6 | 1/19 |

### ANCHOR_fused on NACT-Pilot (n = 46)

Residual-subtype share, pool vs label-free estimate vs actual: HR+/HER2- 0.49 / 0.56 / 0.51; HR+/HER2+ 0.15 / 0.18 / 0.20; HR-/HER2+ 0.04 / 0.05 / 0.12; TN 0.31 / 0.20 / 0.17.

| Threshold | λ | Missed / residual = FNR (95% CI) | % pCR cleared | HR+/HER2- missed | HR+/HER2+ missed | HR-/HER2+ missed | TN missed |
|---|---|---|---|---|---|---|---|
| pooled CRC (cal + OOF) | 0.442 | 0/41 = 0.000 (0.000–0.086) | 20% | 0/21 | 0/8 | 0/5 | 0/7 |
| mix-weighted (label-free) | 0.453 | 0/41 = 0.000 (0.000–0.086) | 20% | 0/21 | 0/8 | 0/5 | 0/7 |
| mix-robust ρ = 1.5 | 0.407 | 0/41 = 0.000 (0.000–0.086) | 20% | 0/21 | 0/8 | 0/5 | 0/7 |
| mix-robust ρ = 2.0 | 0.380 | 0/41 = 0.000 (0.000–0.086) | 20% | 0/21 | 0/8 | 0/5 | 0/7 |
| mix-robust ρ = 3.0 | 0.359 | 0/41 = 0.000 (0.000–0.086) | 0% | 0/21 | 0/8 | 0/5 | 0/7 |

## ANCHOR_v2: simulation (500 halves of the pool; cells = mean target FNR / % pCR cleared)

| Target mix | ρ needed | pooled | mix-weighted | robust ρ=1.5 | robust ρ=2.0 | robust ρ=3.0 |
|---|---|---|---|---|---|---|
| I-SPY 2 mix | 1.01 | 0.098 / 38% | 0.096 / 37% | 0.066 / 27% | 0.049 / 22% | 0.037 / 18% |
| TN ×2 | 1.52 | **0.114** / 37% | 0.096 / 31% | 0.079 / 25% | 0.058 / 19% | 0.044 / 16% |
| HER2+ ×2 | 1.69 | **0.118** / 42% | 0.095 / 37% | 0.078 / 33% | 0.059 / 27% | 0.045 / 23% |
| TN and HER2+ ×1.5 | 1.21 | **0.116** / 39% | 0.096 / 34% | 0.078 / 29% | 0.059 / 23% | 0.045 / 19% |
| HR+/HER2− ×1.5 | 1.20 | 0.080 / 36% | 0.096 / 40% | 0.054 / 26% | 0.040 / 20% | 0.030 / 17% |
| Indian mix (illustrative) | 1.82 | 0.097 / 43% | 0.093 / 42% | 0.068 / 34% | 0.053 / 28% | 0.042 / 24% |

Bold = mean target FNR above α. ρ needed = largest ratio of the target residual-subtype share to the pool's.

### ANCHOR_v2 on I-SPY 1 (n = 112)

Residual-subtype share, pool vs label-free estimate vs actual: HR+/HER2- 0.49 / 0.59 / 0.59; HR+/HER2+ 0.15 / 0.12 / 0.11; HR-/HER2+ 0.04 / 0.06 / 0.07; TN 0.31 / 0.24 / 0.23.

| Threshold | λ | Missed / residual = FNR (95% CI) | % pCR cleared | HR+/HER2- missed | HR+/HER2+ missed | HR-/HER2+ missed | TN missed |
|---|---|---|---|---|---|---|---|
| pooled CRC (cal + OOF) | 0.445 | 10/82 = 0.122 (0.060–0.213) | 67% | 0/48 | 1/9 | 3/6 | 6/19 |
| mix-weighted (label-free) | 0.458 | 11/82 = 0.134 (0.069–0.227) | 67% | 0/48 | 1/9 | 3/6 | 7/19 |
| mix-robust ρ = 1.5 | 0.392 | 9/82 = 0.110 (0.051–0.198) | 53% | 0/48 | 0/9 | 3/6 | 6/19 |
| mix-robust ρ = 2.0 | 0.355 | 6/82 = 0.073 (0.027–0.152) | 47% | 0/48 | 0/9 | 3/6 | 3/19 |
| mix-robust ρ = 3.0 | 0.342 | 6/82 = 0.073 (0.027–0.152) | 47% | 0/48 | 0/9 | 3/6 | 3/19 |

