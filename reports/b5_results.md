# B5: four-visit deep model

Pre-registered decision (cal only): see [v2_results.md](v2_results.md). Test and I-SPY 1 rows are exploratory (one logged look). CRC α = 0.10, threshold from I-SPY 2 cal.

| Model | Cal AUROC | Cal halves: % pCR cleared | Test AUROC (95% CI) | Test: missed / residual (FNR) | Test: % pCR cleared | I-SPY 1 AUROC | I-SPY 1: missed / residual (FNR) | I-SPY 1: % pCR cleared |
|---|---|---|---|---|---|---|---|---|
| frozen Siamese (T0 + T3, 96³) | 0.708 | 19% | 0.744 (0.67–0.82) | 3/115 = 0.026 | 20% | 0.715 | 5/82 = 0.061 | 13% |
| control (T0 + T3, 64³) | 0.691 | 18% | 0.745 (0.66–0.82) | 5/115 = 0.043 | 30% | 0.695 | 3/82 = 0.037 | 17% |
| four-visit (T0–T3, 64³) | 0.699 | 16% | 0.738 (0.66–0.81) | 5/115 = 0.043 | 17% | 0.638 | 4/82 = 0.049 | 3% |

Seed spread (mean SD of the 5 seed scores per cal / test patient): control (T0 + T3, 64³) 0.143, four-visit (T0–T3, 64³) 0.133.
