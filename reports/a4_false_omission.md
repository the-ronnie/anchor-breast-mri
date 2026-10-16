# A4: certifying the false-omission rate (share of cleared patients with residual disease)

Conformal selection (Jin & Candès 2023): conformal p-values for 'residual disease' + Benjamini–Hochberg over the batch of new patients; guarantees E[false omissions / cleared] ≤ q when calibration and new patients are exchangeable. Realised false-omission rate (FOR) = 1 − NPV; an empty selection counts as FOR 0.

## I-SPY 2 cal + test, 200 random 50/50 re-splits

| Model | Rule | Mean FOR | P(FOR > q) | % of all cleared | % of pCR cleared | Mean FNR | Runs clearing anyone |
|---|---|---|---|---|---|---|---|
| ANCHOR (fused) | conformal selection, q = 0.05 | 0.002 | 0.01 | 0% | 0% | 0.000 | 0% |
| ANCHOR (fused) | conformal selection, q = 0.10 | 0.061 | 0.21 | 2% | 4% | 0.009 | 22% |
| ANCHOR (fused) | conformal selection, q = 0.15 | 0.116 | 0.39 | 4% | 9% | 0.020 | 41% |
| ANCHOR (fused) | conformal selection, q = 0.20 | 0.181 | 0.49 | 10% | 19% | 0.047 | 62% |
| ANCHOR (fused) | conformal selection, q = 0.30 | 0.305 | 0.60 | 27% | 52% | 0.146 | 94% |
| ANCHOR (fused) | FNR rule (CRC, α = 0.10) | 0.297 | – | 22% | 45% | 0.102 | 100% |
| ANCHOR-tab-core | conformal selection, q = 0.05 | 0.002 | 0.01 | 0% | 0% | 0.000 | 1% |
| ANCHOR-tab-core | conformal selection, q = 0.10 | 0.052 | 0.18 | 2% | 4% | 0.008 | 20% |
| ANCHOR-tab-core | conformal selection, q = 0.15 | 0.125 | 0.34 | 6% | 12% | 0.023 | 54% |
| ANCHOR-tab-core | conformal selection, q = 0.20 | 0.179 | 0.42 | 10% | 21% | 0.042 | 72% |
| ANCHOR-tab-core | conformal selection, q = 0.30 | 0.285 | 0.53 | 25% | 48% | 0.130 | 94% |
| ANCHOR-tab-core | FNR rule (CRC, α = 0.10) | 0.288 | – | 21% | 44% | 0.097 | 100% |
| B2 published-style | conformal selection, q = 0.05 | 0.003 | 0.01 | 0% | 0% | 0.001 | 1% |
| B2 published-style | conformal selection, q = 0.10 | 0.045 | 0.14 | 1% | 3% | 0.006 | 14% |
| B2 published-style | conformal selection, q = 0.15 | 0.110 | 0.34 | 4% | 8% | 0.017 | 40% |
| B2 published-style | conformal selection, q = 0.20 | 0.182 | 0.47 | 7% | 14% | 0.034 | 62% |
| B2 published-style | conformal selection, q = 0.30 | 0.288 | 0.48 | 15% | 27% | 0.087 | 86% |
| B2 published-style | FNR rule (CRC, α = 0.10) | 0.370 | – | 17% | 31% | 0.097 | 100% |
| B0 clinical | conformal selection, q = 0.05 | 0.000 | 0.00 | 0% | 0% | 0.000 | 0% |
| B0 clinical | conformal selection, q = 0.10 | 0.026 | 0.07 | 1% | 1% | 0.003 | 8% |
| B0 clinical | conformal selection, q = 0.15 | 0.076 | 0.23 | 2% | 4% | 0.010 | 23% |
| B0 clinical | conformal selection, q = 0.20 | 0.139 | 0.41 | 5% | 10% | 0.026 | 44% |
| B0 clinical | conformal selection, q = 0.30 | 0.271 | 0.49 | 14% | 25% | 0.079 | 82% |
| B0 clinical | FNR rule (CRC, α = 0.10) | 0.338 | – | 18% | 34% | 0.095 | 100% |

## I-SPY 2 cal → I-SPY 1 (n = 112), one shot

| Model | Rule | Mean FOR | P(FOR > q) | % of all cleared | % of pCR cleared | Mean FNR | Runs clearing anyone |
|---|---|---|---|---|---|---|---|
| ANCHOR (fused) | conformal selection, q = 0.05 | 0.000 | 0.00 | 0% | 0% | 0.000 | 0% |
| ANCHOR (fused) | conformal selection, q = 0.10 | 0.500 | 1.00 | 7% | 13% | 0.049 | 100% |
| ANCHOR (fused) | conformal selection, q = 0.15 | 0.375 | 1.00 | 14% | 33% | 0.073 | 100% |
| ANCHOR (fused) | conformal selection, q = 0.20 | 0.375 | 1.00 | 14% | 33% | 0.073 | 100% |
| ANCHOR (fused) | conformal selection, q = 0.30 | 0.526 | 1.00 | 51% | 90% | 0.366 | 100% |
| ANCHOR (fused) | FNR rule (CRC, α = 0.10) | 0.308 | – | 23% | 60% | 0.098 | 100% |
| ANCHOR-tab-core | conformal selection, q = 0.05 | 0.000 | 0.00 | 0% | 0% | 0.000 | 0% |
| ANCHOR-tab-core | conformal selection, q = 0.10 | 0.346 | 1.00 | 23% | 57% | 0.110 | 100% |
| ANCHOR-tab-core | conformal selection, q = 0.15 | 0.370 | 1.00 | 24% | 57% | 0.122 | 100% |
| ANCHOR-tab-core | conformal selection, q = 0.20 | 0.345 | 1.00 | 26% | 63% | 0.122 | 100% |
| ANCHOR-tab-core | conformal selection, q = 0.30 | 0.630 | 1.00 | 65% | 90% | 0.561 | 100% |
| ANCHOR-tab-core | FNR rule (CRC, α = 0.10) | 0.323 | – | 28% | 70% | 0.122 | 100% |
| B2 published-style | conformal selection, q = 0.05 | 0.000 | 0.00 | 0% | 0% | 0.000 | 0% |
| B2 published-style | conformal selection, q = 0.10 | 0.423 | 1.00 | 23% | 50% | 0.134 | 100% |
| B2 published-style | conformal selection, q = 0.15 | 0.483 | 1.00 | 26% | 50% | 0.171 | 100% |
| B2 published-style | conformal selection, q = 0.20 | 0.487 | 1.00 | 35% | 67% | 0.232 | 100% |
| B2 published-style | conformal selection, q = 0.30 | 0.577 | 1.00 | 46% | 73% | 0.366 | 100% |
| B2 published-style | FNR rule (CRC, α = 0.10) | 0.500 | – | 34% | 63% | 0.232 | 100% |

## I-SPY 1 local, 200 random 50/50 splits

| Model | Rule | Mean FOR | P(FOR > q) | % of all cleared | % of pCR cleared | Mean FNR | Runs clearing anyone |
|---|---|---|---|---|---|---|---|
| ANCHOR (fused) | conformal selection, q = 0.05 | 0.000 | 0.00 | 0% | 0% | 0.000 | 0% |
| ANCHOR (fused) | conformal selection, q = 0.10 | 0.019 | 0.04 | 1% | 2% | 0.006 | 4% |
| ANCHOR (fused) | conformal selection, q = 0.15 | 0.053 | 0.11 | 3% | 5% | 0.017 | 11% |
| ANCHOR (fused) | conformal selection, q = 0.20 | 0.112 | 0.25 | 7% | 13% | 0.040 | 25% |
| ANCHOR (fused) | conformal selection, q = 0.30 | 0.220 | 0.46 | 17% | 34% | 0.104 | 50% |
| ANCHOR (fused) | FNR rule (CRC, α = 0.10) | 0.344 | – | 19% | 44% | 0.093 | 100% |
| ANCHOR-tab-core | conformal selection, q = 0.05 | 0.000 | 0.00 | 0% | 0% | 0.000 | 0% |
| ANCHOR-tab-core | conformal selection, q = 0.10 | 0.019 | 0.04 | 1% | 2% | 0.006 | 4% |
| ANCHOR-tab-core | conformal selection, q = 0.15 | 0.040 | 0.09 | 2% | 5% | 0.015 | 9% |
| ANCHOR-tab-core | conformal selection, q = 0.20 | 0.093 | 0.21 | 5% | 10% | 0.029 | 21% |
| ANCHOR-tab-core | conformal selection, q = 0.30 | 0.213 | 0.44 | 16% | 33% | 0.097 | 50% |
| ANCHOR-tab-core | FNR rule (CRC, α = 0.10) | 0.300 | – | 18% | 45% | 0.085 | 99% |
| B2 published-style | conformal selection, q = 0.05 | 0.000 | 0.00 | 0% | 0% | 0.000 | 0% |
| B2 published-style | conformal selection, q = 0.10 | 0.010 | 0.02 | 0% | 1% | 0.003 | 2% |
| B2 published-style | conformal selection, q = 0.15 | 0.033 | 0.07 | 1% | 3% | 0.009 | 6% |
| B2 published-style | conformal selection, q = 0.20 | 0.079 | 0.16 | 4% | 7% | 0.025 | 16% |
| B2 published-style | conformal selection, q = 0.30 | 0.200 | 0.37 | 11% | 20% | 0.077 | 42% |
| B2 published-style | FNR rule (CRC, α = 0.10) | 0.367 | – | 16% | 36% | 0.092 | 98% |

## Per subtype (ANCHOR fused, I-SPY 2 re-splits)

Mean realised FOR among cleared patients of each subtype, and mean number cleared per half-split (174 patients).

| Subtype | FOR, selection q = 0.15 | cleared | FOR, FNR rule α = 0.10 | cleared |
|---|---|---|---|---|
| HR+/HER2- | 0.239 | 0.1 | 0.339 | 2.9 |
| HR+/HER2+ | 0.142 | 0.7 | 0.405 | 5.4 |
| HR-/HER2+ | 0.188 | 3.0 | 0.171 | 10.6 |
| TN | 0.393 | 3.8 | 0.336 | 19.6 |
