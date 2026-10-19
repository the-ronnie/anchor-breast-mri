# H8: women aged ≥ 60

Pre-registration: [round5_preregistration.md](round5_preregistration.md).

## Part A: what is different about older women? (descriptive, all I-SPY 2)

| Quantity | Group | ≥ 60: median | < 60: median | Mann–Whitney p |
|---|---|---|---|---|
| ANCHOR (fused) score | residual | 0.761 | 0.792 | 0.069 |
| tab-core score | residual | 0.768 | 0.773 | 0.199 |
| T0 FTV (mL) | residual | 10.6 | 16.8 | 0.001 |
| T3 FTV (mL) | residual | 0.657 | 0.993 | 0.017 |
| FTV change (%) | residual | -93 | -93.5 | 0.453 |
| bed residue (mL) | residual | 0.245 | 0.521 | 0.008 |
| bed residue / T0 FTV | residual | 0.0235 | 0.0319 | 0.140 |
| share of T3 FTV in bed | residual | 0.548 | 0.606 | 0.235 |
| BPE proxy at T3 | residual | 31 | 32 | 0.501 |
| BPE proxy at T0 | residual | 29.9 | 32.9 | 0.489 |
| ANCHOR (fused) score | pCR | 0.454 | 0.555 | 0.005 |
| tab-core score | pCR | 0.474 | 0.546 | 0.005 |
| T0 FTV (mL) | pCR | 9.82 | 10.6 | 0.316 |
| T3 FTV (mL) | pCR | 0.186 | 0.302 | 0.262 |
| FTV change (%) | pCR | -98.9 | -97.5 | 0.326 |
| bed residue (mL) | pCR | 0.0413 | 0.0563 | 0.166 |
| bed residue / T0 FTV | pCR | 0.00295 | 0.00433 | 0.196 |
| share of T3 FTV in bed | pCR | 0.225 | 0.299 | 0.148 |
| BPE proxy at T3 | pCR | 25.2 | 32.7 | 0.009 |
| BPE proxy at T0 | pCR | 28.9 | 33.2 | 0.030 |

Treatment class by age (row shares):

| old   |   Chemotherapy only |   HER2-targeted |   Immunotherapy |   Other targeted |   PARP + platinum |
|:------|--------------------:|----------------:|----------------:|-----------------:|------------------:|
| < 60  |                0.18 |            0.3  |            0.07 |             0.37 |              0.07 |
| ≥ 60  |                0.15 |            0.31 |            0.06 |             0.4  |              0.08 |

## Part B: age-mix-weighted CRC (cal + train OOF pool, 500 halves; cells = mean target FNR / % pCR cleared)

| Target age mix | pooled | age-mix weighted | age × subtype weighted |
|---|---|---|---|
| I-SPY 2 age mix | 0.098 / 34% | 0.097 / 34% | 0.095 / 34% |
| ≥ 60 ×2 | **0.104** / 37% | 0.095 / 35% | 0.094 / 35% |
| ≥ 60 ×3 | **0.108** / 39% | 0.093 / 36% | 0.091 / 36% |
| ≥ 60 ×0.5 (younger) | 0.094 / 32% | 0.096 / 33% | 0.095 / 33% |

Bold = mean target FNR above α. Per-age-band residual rate in I-SPY 2: < 40 0.67, 40–49 0.64, 50–59 0.65, ≥ 60 0.69.
