# C6: label-free signals for deferring cleared patients (ANCHOR fused, α = 0.10)

Fused threshold λ = 0.476 (I-SPY 2 cal). Among cleared patients, the top q by each signal are deferred to standard work-up. Cells: missed residual cases removed / pCR patients lost. 'random' = expected under random deferral.

## I-SPY 2 cal + test: 54 cleared, of whom 16 have residual disease

| Signal | q = 10% | q = 20% | q = 30% |
|---|---|---|---|
| seed_sd | 3 / 3 | 4 / 7 | 7 / 10 |
| ood | 1 / 5 | 3 / 8 | 5 / 12 |
| reg_fail | 1 / 5 | 3 / 8 | 5 / 12 |
| scatter | 2 / 4 | 3 / 8 | 5 / 12 |
| near_threshold | 3 / 3 | 5 / 6 | 6 / 11 |
| random (expected) | 1.6 / 3.8 | 3.2 / 7.6 | 4.8 / 11.4 |

## I-SPY 1: 26 cleared, of whom 8 have residual disease

| Signal | q = 10% | q = 20% | q = 30% |
|---|---|---|---|
| seed_sd | 0 / 3 | 0 / 6 | 0 / 8 |
| ood | 1 / 2 | 2 / 4 | 3 / 5 |
| reg_fail | 2 / 1 | 3 / 3 | 4 / 4 |
| scatter | 1 / 2 | 2 / 4 | 3 / 5 |
| near_threshold | 1 / 2 | 2 / 4 | 2 / 6 |
| random (expected) | 0.8 / 1.8 | 1.6 / 3.6 | 2.4 / 5.4 |

## NACT-Pilot: 1 cleared, of whom 0 have residual disease

| Signal | q = 10% | q = 20% | q = 30% |
|---|---|---|---|
| seed_sd | 0 / 1 | 0 / 1 | 0 / 1 |
| ood | 0 / 1 | 0 / 1 | 0 / 1 |
| reg_fail | 0 / 1 | 0 / 1 | 0 / 1 |
| scatter | 0 / 1 | 0 / 1 | 0 / 1 |
| near_threshold | 0 / 1 | 0 / 1 | 0 / 1 |
| random (expected) | 0.0 / 0.1 | 0.0 / 0.2 | 0.0 / 0.3 |

