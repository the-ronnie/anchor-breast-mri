# X5 (tabular): what drives ANCHOR v2

Refit check: v2 cal scores reproduce preds/ANCHOR_v2.csv to 8.0e-04. No test data.

## 1. Standardised coefficients (log-odds of residual disease per SD; bootstrap 95% CI, 200 refits)

| Feature | Group | Coefficient | 95% CI |
|---|---|---|---|
| chg23_persist | trajectory (T1 / T2) | +0.34 | +0.14 to +0.51 * |
| subtype_HR+/HER2- | subtype | +0.33 | +0.17 to +0.49 * |
| bed_resid_frac_of_T0_ftv | tumour bed | +0.32 | +0.22 to +0.43 * |
| pch1_ftv_ml | trajectory (T1 / T2) | +0.30 | +0.09 to +0.46 * |
| bed2_resid_ftv_ml | trajectory (T1 / T2) | -0.27 | -0.44 to +0.11 |
| subtype_HR-/HER2+ | subtype | -0.26 | -0.42 to -0.12 * |
| T0_ftv_ld_mm | size | +0.22 | +0.07 to +0.33 * |
| chg12_persist | trajectory (T1 / T2) | +0.21 | +0.04 to +0.39 * |
| subtype_TN | subtype | -0.21 | -0.43 to -0.04 * |
| pch_ftv_ml | T0→T3 change | +0.17 | +0.02 to +0.29 * |
| pat3_radial_mean | trajectory (T1 / T2) | -0.16 | -0.37 to +0.04 |
| pch_ftv_ld_mm | T0→T3 change | +0.15 | +0.03 to +0.31 * |
| T3_ftv_frac_inside_bed | tumour bed | +0.15 | -0.04 to +0.35 |
| T3_ftv_ld_mm | size | +0.15 | +0.03 to +0.26 * |
| log_T0_ftv | size | -0.10 | -0.28 to +0.09 |
| bed_T3_washout | kinetics | -0.07 | -0.23 to +0.09 |
| bed_T3_pe_mean | kinetics | -0.07 | -0.17 to +0.12 |
| T0_ftv_sphericity | shape | -0.05 | -0.23 to +0.11 |
| T3_ftv_sphericity | shape | -0.04 | -0.21 to +0.12 |
| chg23_new_frac | trajectory (T1 / T2) | -0.04 | -0.17 to +0.14 |
| bed_T3_pe_p95 | kinetics | -0.03 | -0.20 to +0.13 |
| log_T3_ftv | size | +0.03 | -0.13 to +0.19 |
| pch2_ftv_ml | trajectory (T1 / T2) | -0.01 | -0.19 to +0.17 |
| bed_resid_ftv_ml | tumour bed | +0.01 | -0.13 to +0.15 |
| bed_T3_ser_mean | kinetics | +0.00 | -0.19 to +0.14 |

\* CI excludes 0.

## 2. Permutation importance on I-SPY 2 cal (20 permutations per feature)

Baseline: AUROC 0.793, certified yield (cal halves) 35%.

| Feature | Group | AUROC drop | Certified-yield drop (points) |
|---|---|---|---|
| T3_ftv_frac_inside_bed | tumour bed | +0.004 | +3.2 |
| chg12_persist | trajectory (T1 / T2) | +0.007 | +2.8 |
| chg23_persist | trajectory (T1 / T2) | +0.020 | +2.8 |
| pat3_radial_mean | trajectory (T1 / T2) | +0.010 | +2.0 |
| pch1_ftv_ml | trajectory (T1 / T2) | +0.004 | +1.6 |
| chg23_new_frac | trajectory (T1 / T2) | -0.001 | +0.2 |
| bed2_resid_ftv_ml | trajectory (T1 / T2) | -0.001 | +0.2 |
| bed_resid_ftv_ml | tumour bed | +0.000 | +0.1 |
| bed_T3_ser_mean | kinetics | +0.000 | +0.1 |
| pch2_ftv_ml | trajectory (T1 / T2) | +0.000 | +0.0 |
| T0_ftv_ld_mm | size | +0.008 | -0.1 |
| bed_resid_frac_of_T0_ftv | tumour bed | +0.014 | -0.1 |
| bed_T3_washout | kinetics | +0.000 | -0.2 |
| pch_ftv_ml | T0→T3 change | +0.002 | -0.2 |
| log_T3_ftv | size | -0.000 | -0.5 |
| bed_T3_pe_p95 | kinetics | +0.000 | -0.5 |
| bed_T3_pe_mean | kinetics | +0.001 | -0.6 |
| pch_ftv_ld_mm | T0→T3 change | -0.003 | -0.6 |
| T3_ftv_sphericity | shape | -0.002 | -1.0 |
| T0_ftv_sphericity | shape | -0.001 | -1.3 |
| log_T0_ftv | size | +0.001 | -1.3 |
| T3_ftv_ld_mm | size | -0.001 | -2.0 |

By group (sum of single-feature drops): T0→T3 change AUROC -0.001, yield -0.8; kinetics AUROC +0.002, yield -1.1; shape AUROC -0.002, yield -2.3; size AUROC +0.008, yield -3.9; trajectory (T1 / T2) AUROC +0.040, yield +9.8; tumour bed AUROC +0.018, yield +3.2.

## 3. Who does v2 clear that tab-core does not?

| Cohort | Newly cleared (pCR / residual) | Trajectory-block logit contribution: newly cleared | all cleared by both |
|---|---|---|---|
| I-SPY 2 cal | 4 / 3 | -0.76 | -0.60 |
| I-SPY 1 | 2 / 3 | -0.59 | -0.35 |

### The 3 I-SPY 1 TN residual cases newly cleared by v2 (medians)

| Feature | These cases | I-SPY 2 TN residual (train + cal) | I-SPY 2 TN pCR (train + cal) |
|---|---|---|---|
| pch1_ftv_ml | -57.3 | -29.4 | -54.2 |
| pch2_ftv_ml | -98.9 | -78.9 | -92.3 |
| bed2_resid_ftv_ml | 0.265 | 1.77 | 0.416 |
| chg12_persist | 0.24 | 0.471 | 0.338 |
| chg23_persist | 0.0054 | 0.269 | 0.101 |
| chg23_new_frac | 0.815 | 0.136 | 0.248 |
| pat3_radial_mean | 1.39 | 1.76 | 2.62 |
| bed_resid_ftv_ml | 0.101 | 0.525 | 0.0737 |
| pch_ftv_ml | -99.6 | -92 | -97.3 |
