# Tier 1 baselines (our features; test split untouched)

Patients with features: 234

FTV validation vs published sheet: n_overlap 113, T0_ftv_ml_vs_pub_spearman 1.000, T0_ftv_ml_median_abs_diff_cc 0.000, T3_ftv_ml_vs_pub_spearman 0.999, T3_ftv_ml_median_abs_diff_cc 0.000

| Model | n train / cal | Train OOF AUROC (95% CI) | Cal AUROC (95% CI) | OOF by subtype |
|---|---|---|---|---|
| B0_clinical | 138 / 49 | 0.688 (0.597–0.780) | 0.624 (0.444–0.788) | HR+/HER2- 0.66, HR+/HER2+ 0.63, HR-/HER2+ 0.88, TN 0.51 |
| B1_ftv_T3 | 138 / 49 | 0.584 (0.488–0.686) | 0.612 (0.446–0.773) | HR+/HER2- 0.62, HR+/HER2+ 0.42, HR-/HER2+ 0.69, TN 0.59 |
| B1_ftv_T3_pch | 138 / 49 | 0.574 (0.477–0.676) | 0.610 (0.440–0.773) | HR+/HER2- 0.62, HR+/HER2+ 0.46, HR-/HER2+ 0.69, TN 0.55 |
| B2_multifeature | 138 / 49 | 0.541 (0.445–0.641) | 0.531 (0.356–0.714) | HR+/HER2- 0.57, HR+/HER2+ 0.41, HR-/HER2+ 0.67, TN 0.53 |
| B2_multifeature_subtype | 138 / 49 | 0.595 (0.498–0.693) | 0.616 (0.426–0.796) | HR+/HER2- 0.50, HR+/HER2+ 0.42, HR-/HER2+ 0.62, TN 0.48 |
| B4_nnunet_T3 | 138 / 49 | 0.619 (0.524–0.721) | 0.659 (0.443–0.849) | HR+/HER2- 0.45, HR+/HER2+ 0.58, HR-/HER2+ 0.48, TN 0.44 |
| ANCHOR_tab_bed | 138 / 49 | 0.676 (0.580–0.765) | 0.673 (0.500–0.842) | HR+/HER2- 0.59, HR+/HER2+ 0.51, HR-/HER2+ 0.86, TN 0.60 |

## Single features (train + cal, direction-free AUROC)

| Feature | AUROC |
|---|---|
| T3_ftv_ml | 0.652 |
| pch_ftv_ml | 0.666 |
| T3_ftv_ld_mm | 0.575 |
| pch_ftv_ld_mm | 0.542 |
| bed_resid_ftv_ml | 0.705 |
| bed_resid_frac_of_T0_ftv | 0.704 |
| bed_T3_enh_frac | 0.516 |
| nn_T3_ml | 0.548 |

## Segmentation shift (N3), MAMA-MIA nnU-Net, out-of-fold models, train + cal

| Group | n | T0 Dice vs expert (median) | T0 Dice vs UCSF FTV | T3 Dice vs UCSF FTV | T3 non-empty | T3 predicted mL (median) |
|---|---|---|---|---|---|---|
| all | 187 | 0.882 | 0.638 | 0.006 | 0.94 | 4.45 |
| pCR | 67 | 0.897 | 0.651 | 0.000 | 0.93 | 3.38 |
| residual | 120 | 0.874 | 0.627 | 0.045 | 0.95 | 4.75 |
| HR+/HER2- | 68 | 0.889 | 0.700 | 0.013 | 0.91 | 5.15 |
| HR+/HER2+ | 35 | 0.823 | 0.552 | 0.002 | 1.00 | 4.63 |
| HR-/HER2+ | 14 | 0.871 | 0.624 | 0.008 | 0.93 | 5.74 |
| TN | 70 | 0.896 | 0.616 | 0.002 | 0.94 | 2.50 |
