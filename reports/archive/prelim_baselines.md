# Preliminary baselines (no images; test split untouched)

Frozen split v1. B0 uses all eligible train/cal patients; B1/B2 use the 309 train/cal patients in the published Li et al. 2020 feature sheet. Positive class = residual disease.

| Model | n train / cal | Train 5-fold OOF AUROC (95% CI) | Cal AUROC (95% CI) | OOF AUROC by subtype |
|---|---|---|---|---|
| B0a_subtype_age | 517 / 173 | 0.681 (0.633–0.729) | 0.691 (0.607–0.775) | HR+/HER2- 0.54, HR+/HER2+ 0.43, HR-/HER2+ 0.54, TN 0.50 |
| B0b_subtype_age_mp_arm | 517 / 173 | 0.699 (0.649–0.746) | 0.704 (0.619–0.786) | HR+/HER2- 0.62, HR+/HER2+ 0.61, HR-/HER2+ 0.72, TN 0.50 |
| B1a_ftv_T3 | 217 / 92 | 0.572 (0.489–0.651) | 0.657 (0.540–0.771) | HR+/HER2- 0.68, HR+/HER2+ 0.51, HR-/HER2+ 0.62, TN 0.53 |
| B1b_ftv_T3_pch | 217 / 92 | 0.562 (0.480–0.640) | 0.713 (0.598–0.819) | HR+/HER2- 0.68, HR+/HER2+ 0.57, HR-/HER2+ 0.61, TN 0.47 |
| B1c_ftv_T3_pch_subtype | 217 / 92 | 0.675 (0.602–0.748) | 0.802 (0.692–0.892) | HR+/HER2- 0.68, HR+/HER2+ 0.53, HR-/HER2+ 0.52, TN 0.47 |
| B2a_multifeature | 217 / 92 | 0.695 (0.609–0.766) | 0.753 (0.638–0.860) | HR+/HER2- 0.66, HR+/HER2+ 0.77, HR-/HER2+ 0.64, TN 0.69 |
| B2b_multifeature_subtype | 217 / 92 | 0.746 (0.667–0.814) | 0.818 (0.708–0.908) | HR+/HER2- 0.68, HR+/HER2+ 0.75, HR-/HER2+ 0.53, TN 0.68 |

## Single published features (train + cal, direction-free AUROC)

| Feature | AUROC |
|---|---|
| FTV_pch_T0_T3 | 0.664 |
| VOLUME_TUM_BLU_V40 | 0.640 |
| log_VOLUME_TUM_BLU_V40 | 0.640 |
| LD_T3 | 0.759 |
| LD_pch_T0_T3 | 0.744 |
| FTV_pch_T0_T2 | 0.712 |
| BPE_pch_T0_T3 | 0.557 |
| SPHERICITY_T3 | 0.533 |

## Single features by subtype

| Subtype | FTV_pch_T0_T3 | log_VOLUME_TUM_BLU_V40 | LD_T3 |
|---|---|---|---|
| HR+/HER2- | 0.739 | 0.727 | 0.722 |
| HR+/HER2+ | 0.623 | 0.611 | 0.816 |
| HR-/HER2+ | 0.684 | 0.699 | 0.827 |
| TN | 0.646 | 0.620 | 0.756 |
