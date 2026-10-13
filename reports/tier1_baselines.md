# Tier 1 baselines (our features; test split untouched)

Patients with features: 865

FTV validation vs published sheet: n_overlap 380, T0_ftv_ml_vs_pub_spearman 1.000, T0_ftv_ml_median_abs_diff_cc 0.000, T3_ftv_ml_vs_pub_spearman 0.997, T3_ftv_ml_median_abs_diff_cc 0.000

| Model | n train / cal | Train OOF AUROC (95% CI) | Cal AUROC (95% CI) | OOF by subtype |
|---|---|---|---|---|
| B0_clinical | 517 / 173 | 0.699 (0.649–0.746) | 0.704 (0.619–0.786) | HR+/HER2- 0.62, HR+/HER2+ 0.61, HR-/HER2+ 0.72, TN 0.50 |
| B1_ftv_T3 | 517 / 173 | 0.682 (0.633–0.731) | 0.662 (0.576–0.746) | HR+/HER2- 0.74, HR+/HER2+ 0.61, HR-/HER2+ 0.66, TN 0.68 |
| B1_ftv_T3_pch | 517 / 173 | 0.687 (0.640–0.736) | 0.677 (0.592–0.758) | HR+/HER2- 0.75, HR+/HER2+ 0.62, HR-/HER2+ 0.63, TN 0.68 |
| B2_multifeature | 517 / 173 | 0.657 (0.606–0.707) | 0.643 (0.556–0.728) | HR+/HER2- 0.71, HR+/HER2+ 0.58, HR-/HER2+ 0.64, TN 0.65 |
| B2_multifeature_subtype | 517 / 173 | 0.737 (0.695–0.780) | 0.734 (0.656–0.813) | HR+/HER2- 0.69, HR+/HER2+ 0.58, HR-/HER2+ 0.64, TN 0.65 |
| B3_radiomics | 517 / 173 | 0.781 (0.735–0.822) | 0.730 (0.657–0.803) | HR+/HER2- 0.75, HR+/HER2+ 0.75, HR-/HER2+ 0.68, TN 0.71 |
| B4_nnunet_T3 | 517 / 173 | 0.700 (0.651–0.747) | 0.708 (0.625–0.787) | HR+/HER2- 0.55, HR+/HER2+ 0.58, HR-/HER2+ 0.61, TN 0.56 |
| ANCHOR_tab_bed | 517 / 173 | 0.778 (0.738–0.818) | 0.774 (0.701–0.846) | HR+/HER2- 0.75, HR+/HER2+ 0.67, HR-/HER2+ 0.74, TN 0.70 |
| ANCHOR_tab_core | 517 / 173 | 0.771 (0.730–0.811) | 0.774 (0.699–0.848) | HR+/HER2- 0.75, HR+/HER2+ 0.65, HR-/HER2+ 0.74, TN 0.69 |

## Single features (train + cal, direction-free AUROC)

| Feature | AUROC |
|---|---|
| T3_ftv_ml | 0.684 |
| pch_ftv_ml | 0.688 |
| T3_ftv_ld_mm | 0.595 |
| pch_ftv_ld_mm | 0.564 |
| bed_resid_ftv_ml | 0.726 |
| bed_resid_frac_of_T0_ftv | 0.726 |
| bed_T3_enh_frac | 0.562 |
| nn_T3_ml | 0.535 |

## Segmentation shift (N3), MAMA-MIA nnU-Net, out-of-fold models, train + cal

| Group | n | T0 Dice vs expert (median) | T0 Dice vs UCSF FTV | T3 Dice vs UCSF FTV | T3 non-empty | T3 predicted mL (median) |
|---|---|---|---|---|---|---|
| all | 690 | 0.861 | 0.640 | 0.009 | 0.93 | 4.46 |
| pCR | 234 | 0.874 | 0.650 | 0.000 | 0.91 | 3.65 |
| residual | 456 | 0.854 | 0.635 | 0.036 | 0.95 | 4.65 |
| HR+/HER2- | 272 | 0.868 | 0.666 | 0.022 | 0.93 | 4.71 |
| HR+/HER2+ | 110 | 0.832 | 0.620 | 0.001 | 0.95 | 3.76 |
| HR-/HER2+ | 58 | 0.835 | 0.592 | 0.001 | 0.93 | 4.48 |
| TN | 250 | 0.874 | 0.630 | 0.005 | 0.93 | 4.34 |
