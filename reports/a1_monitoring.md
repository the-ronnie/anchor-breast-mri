# A1 extension: monitoring the miss-rate guarantee after deployment

Anytime-valid Beta-mixture e-process for H0: FNR ≤ 0.1 (alarm when E ≥ 1/δ, δ = 0.05), compared with naive repeated exact binomial tests at level δ after every residual-disease case. Patients arrive in random order; only residual-disease patients carry information about the FNR.

## Synthetic streams (10,000 per row; up to 200 residual-disease cases)

| True FNR | e-process: P(alarm by 50 / 100 / 200 cases) | e-process: median cases to alarm | naive: P(alarm by 50 / 100 / 200) |
|---|---|---|---|
| 0.05 | 0.00 / 0.00 / 0.00 | – | 0.02 / 0.02 / 0.02 |
| 0.10 | 0.03 / 0.03 / 0.03 | – | 0.14 / 0.18 / 0.22 |
| 0.15 | 0.10 / 0.16 / 0.28 | – | 0.44 / 0.62 / 0.83 |
| 0.22 | 0.45 / 0.74 / 0.96 | 55 | 0.83 / 0.97 / 1.00 |
| 0.30 | 0.84 / 0.99 / 1.00 | 22 | 0.98 / 1.00 / 1.00 |

## I-SPY 1 as the deployment site (2,000 random patient orders)

| Model | Realised I-SPY 1 FNR | e-process: P(alarm by 25 / 50 / 75 / 112 patients) | median patients to alarm | naive: P(alarm by 112) |
|---|---|---|---|---|
| ANCHOR (fused) | 0.098 | 0.02 / 0.02 / 0.02 / 0.02 | – | 0.08 |
| ANCHOR-tab (with BPE) | 0.220 | 0.19 / 0.32 / 0.45 / 0.89 | 75 | 1.00 |
| B2 (with BPE) | 0.232 | 0.23 / 0.39 / 0.59 / 1.00 | 66 | 1.00 |
