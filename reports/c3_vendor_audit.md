# C3: miss rate and yield by scanner vendor (α = 0.10)

Vendor of the pre-surgery DCE series. Counts (I-SPY 2 eligible / I-SPY 1 labelled): GE 556 / 76; Siemens 213 / 26; Philips 98 / 10. All patients had the same vendor at T0 and T3.

## ANCHOR (fused)

| Group | I-SPY 2 re-splits: mean FNR (share > α) / % pCR cleared | I-SPY 2 test: missed / residual = FNR (95% CI) | I-SPY 1: missed / residual = FNR (95% CI) | I-SPY 1 % pCR cleared |
|---|---|---|---|---|
| All | 0.093 (0.41) / 43% | 6/115 = 0.05 (0.02–0.11) | 8/82 = 0.10 (0.04–0.18) | 60% (of 30) |
| GE | 0.061 (0.14) / 42% | 2/74 = 0.03 (0.00–0.09) | 7/55 = 0.13 (0.05–0.24) | 57% (of 21) |
| Siemens | 0.142 (0.76) / 52% | 2/26 = 0.08 (0.01–0.25) | 1/21 = 0.05 (0.00–0.24) | 60% (of 5) |
| Philips | 0.146 (0.62) / 38% | 2/15 = 0.13 (0.02–0.40) | 0/6 = 0.00 (0.00–0.46) | 75% (of 4) |

## B2 published-style

| Group | I-SPY 2 re-splits: mean FNR (share > α) / % pCR cleared | I-SPY 2 test: missed / residual = FNR (95% CI) | I-SPY 1: missed / residual = FNR (95% CI) | I-SPY 1 % pCR cleared |
|---|---|---|---|---|
| All | 0.098 (0.43) / 31% | 12/115 = 0.10 (0.06–0.18) | 19/82 = 0.23 (0.15–0.34) | 63% (of 30) |
| GE | 0.086 (0.32) / 30% | 7/74 = 0.09 (0.04–0.19) | 15/55 = 0.27 (0.16–0.41) | 57% (of 21) |
| Siemens | 0.129 (0.72) / 32% | 3/26 = 0.12 (0.02–0.30) | 3/21 = 0.14 (0.03–0.36) | 80% (of 5) |
| Philips | 0.091 (0.34) / 31% | 2/15 = 0.13 (0.02–0.40) | 1/6 = 0.17 (0.00–0.64) | 75% (of 4) |

## Vendor-aware thresholds (ANCHOR fused): per-vendor CRC

Mean realised FNR (share of re-splits > α) / % of pCR cleared on 200 re-splits of I-SPY 2 cal + test; I-SPY 1 one-shot FNR.

| Calibration | Rule | All | GE | Siemens | Philips | I-SPY 1 FNR (all) | I-SPY 1 % pCR cleared |
|---|---|---|---|---|---|---|---|
| cal | pooled | 0.095 (0.43) / 44% | 0.060 (0.07) / 42% | 0.148 (0.82) / 53% | 0.163 (0.68) / 38% | 0.098 | 60% |
| cal | per-vendor | 0.098 (0.44) / 46% | 0.094 (0.40) / 55% | 0.091 (0.35) / 26% | 0.132 (0.59) / 33% | 0.146 | 63% |
| cal+OOF | pooled | 0.056 (0.03) / 28% | 0.036 (0.00) / 29% | 0.108 (0.56) / 27% | 0.051 (0.10) / 23% | 0.073 | 50% |
| cal+OOF | per-vendor | 0.049 (0.00) / 30% | 0.044 (0.00) / 35% | 0.052 (0.07) / 18% | 0.069 (0.28) / 22% | 0.098 | 60% |
