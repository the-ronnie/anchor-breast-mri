# ANCHOR v2: post hoc analyses (after the one logged v2 look)

Not pre-registered. Explains the I-SPY 1 result in [v2_results.md](v2_results.md); does not replace it.

## 1. Shift screen of the trajectory features (no labels; A6 recipe, flag |SMD| > 0.5 or domain AUROC > 0.70)

| Feature | I-SPY 2 median | I-SPY 1 median | SMD | Domain AUROC | Flag |
|---|---|---|---|---|---|
| pch1_ftv_ml | -48.3 | -39.2 | +0.07 | 0.56 |  |
| pch2_ftv_ml | -89.5 | -93.9 | -0.03 | 0.58 |  |
| bed2_resid_ftv_ml | 0.747 | 0.795 | -0.08 | 0.52 |  |
| chg12_persist | 0.366 | 0.496 | +0.32 | 0.59 |  |
| chg23_persist | 0.162 | 0.164 | +0.31 | 0.53 |  |
| chg23_new_frac | 0.176 | 0.133 | +0.18 | 0.53 |  |
| pat3_radial_mean | 2.15 | 1.35 | -0.26 | 0.66 |  |

## 2. Is the I-SPY 1 miss rate above α?

v2 misses 11/82 = 0.134 (95% CI 0.069–0.227); one-sided exact binomial test against α = 0.10: p = 0.19.

## 3. OOF-augmented pooled threshold (A3)

λ: cal only 0.450 (pre-registered); cal + train OOF 0.445 (456 residual cases).

Cells: missed / residual (% pCR cleared).

| Threshold | Cohort | All | HR+/HER2- | HR+/HER2+ | HR-/HER2+ | TN |
|---|---|---|---|---|---|---|
| cal only (pre-registered) | I-SPY 2 test | 7/115 (42%) | 1/56 (0%) | 1/18 (36%) | 1/5 (80%) | 4/36 (48%) |
| cal only (pre-registered) | I-SPY 1 | 11/82 (67%) | 0/48 (17%) | 1/9 (80%) | 3/6 (71%) | 7/19 (83%) |
| cal + train OOF | I-SPY 2 test | 7/115 (42%) | 1/56 (0%) | 1/18 (36%) | 1/5 (80%) | 4/36 (48%) |
| cal + train OOF | I-SPY 1 | 10/82 (67%) | 0/48 (17%) | 1/9 (80%) | 3/6 (71%) | 6/19 (83%) |
