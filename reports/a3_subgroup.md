# A3: per-subtype guarantees with an enlarged calibration set (ANCHOR fused, α = 0.10)

Calibration = I-SPY 2 cal (173; 114 residual) or cal + train out-of-fold scores (690; 456 residual). Residual-disease patients per subtype in cal + OOF: HR+/HER2- 225, HR+/HER2+ 69, HR-/HER2+ 19, TN 143.

## I-SPY 2: 200 random 50/50 re-splits of cal + test

Mean realised FNR (share of re-splits with FNR > α) / mean % of pCR cleared.

| Rule | All | HR+/HER2- | HR+/HER2+ | HR-/HER2+ | TN |
|---|---|---|---|---|---|
| pooled (cal) | 0.093 (0.41) / 43% | 0.016 (0.00) / 14% | 0.115 (0.54) / 29% | 0.347 (0.89) / 90% | 0.166 (0.79) / 45% |
| mondrian (cal) | 0.098 (0.49) / 32% | 0.094 (0.43) / 30% | 0.072 (0.30) / 20% | 0.347 (0.89) / 90% | 0.082 (0.32) / 17% |
| pooled (cal+OOF) | 0.053 (0.01) / 27% | 0.000 (0.00) / 4% | 0.065 (0.28) / 15% | 0.298 (0.87) / 77% | 0.096 (0.41) / 23% |
| mondrian (cal+OOF) | 0.066 (0.03) / 14% | 0.098 (0.50) / 28% | 0.000 (0.00) / 13% | 0.000 (0.00) / 3% | 0.056 (0.14) / 13% |

## I-SPY 1 external (thresholds from all of cal [+ train OOF])

FNR = missed / residual (95% CI); % of pCR cleared.

| Rule | All | HR+/HER2- | HR+/HER2+ | HR-/HER2+ | TN |
|---|---|---|---|---|---|
| pooled (cal) | 8/82 = 0.10 (0.04–0.18); 60% | 1/48 = 0.02 (0.00–0.11); 17% | 1/9 = 0.11 (0.00–0.48); 40% | 3/6 = 0.50 (0.12–0.88); 100% | 3/19 = 0.16 (0.03–0.40); 67% |
| mondrian (cal) | 14/82 = 0.17 (0.10–0.27); 47% | 9/48 = 0.19 (0.09–0.33); 33% | 0/9 = 0.00 (0.00–0.34); 20% | 3/6 = 0.50 (0.12–0.88); 100% | 2/19 = 0.11 (0.01–0.33); 33% |
| pooled (cal+OOF) | 6/82 = 0.07 (0.03–0.15); 50% | 1/48 = 0.02 (0.00–0.11); 0% | 0/9 = 0.00 (0.00–0.34); 40% | 3/6 = 0.50 (0.12–0.88); 86% | 2/19 = 0.11 (0.01–0.33); 58% |
| mondrian (cal+OOF) | 14/82 = 0.17 (0.10–0.27); 30% | 11/48 = 0.23 (0.12–0.37); 50% | 0/9 = 0.00 (0.00–0.34); 20% | 2/6 = 0.33 (0.04–0.78); 43% | 1/19 = 0.05 (0.00–0.26); 17% |
