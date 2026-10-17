# E2: Breast-MRI-NACT-Pilot external test (one shot)

Pre-registration: [e2_nact_preregistration.md](e2_nact_preregistration.md). Every read of the outcome sheet is logged in `test_access_log.csv` (16 Oct: tabular models; 17 Oct: deep / fused added, tabular rows unchanged). Cohort: 64 processed → 46 labelled with receptor status (41 residual, 5 pCR); excluded {'no label': 2, 'no receptor status': 16}. Subtypes: {'HR+/HER2-': 21, 'TN': 11, 'HR+/HER2+': 9, 'HR-/HER2+': 5}.

| Model | AUROC (95% CI) | α | Cleared | % of pCR cleared | Observed FNR (95% CI) | Mondrian FNR | Held? |
|---|---|---|---|---|---|---|---|
| B1_ftv_T3 | 0.907 (0.80–0.98) | 0.10 | 5 | 40% | 0.073 (0.015–0.199) | 0.073 | yes |
| B1_ftv_T3 | 0.907 (0.80–0.98) | 0.05 | 1 | 0% | 0.024 (0.001–0.129) | 0.024 | yes |
| B1_ftv_T3_pch | 0.854 (0.71–0.96) | 0.10 | 6 | 40% | 0.098 (0.027–0.231) | 0.098 | yes |
| B1_ftv_T3_pch | 0.854 (0.71–0.96) | 0.05 | 1 | 0% | 0.024 (0.001–0.129) | 0.024 | yes |
| B2_multifeature_subtype | 0.888 (0.76–0.98) | 0.10 | 6 | 40% | 0.098 (0.027–0.231) | 0.122 | yes |
| B2_multifeature_subtype | 0.888 (0.76–0.98) | 0.05 | 3 | 20% | 0.049 (0.006–0.165) | 0.049 | yes |
| ANCHOR_tab_bed | 0.951 (0.84–1.00) | 0.10 | 4 | 60% | 0.024 (0.001–0.129) | 0.024 | yes |
| ANCHOR_tab_bed | 0.951 (0.84–1.00) | 0.05 | 2 | 40% | 0.000 (0.000–0.086) | 0.000 | yes |
| ANCHOR_tab_core | 0.980 (0.93–1.00) | 0.10 | 3 | 60% | 0.000 (0.000–0.086) | 0.000 | yes |
| ANCHOR_tab_core | 0.980 (0.93–1.00) | 0.05 | 1 | 20% | 0.000 (0.000–0.086) | 0.000 | yes |
| B3_radiomics | 0.883 (0.72–0.99) | 0.10 | 2 | 20% | 0.024 (0.001–0.129) | 0.024 | yes |
| B3_radiomics | 0.883 (0.72–0.99) | 0.05 | 1 | 20% | 0.000 (0.000–0.086) | 0.000 | yes |
| anchor | 0.824 (0.68–0.93) | 0.10 | 2 | 0% | 0.049 (0.006–0.165) | 0.049 | yes |
| anchor | 0.824 (0.68–0.93) | 0.05 | 1 | 0% | 0.024 (0.001–0.129) | 0.024 | yes |
| b5_t3 | 0.868 (0.74–0.96) | 0.10 | 1 | 0% | 0.024 (0.001–0.129) | 0.024 | yes |
| b5_t3 | 0.868 (0.74–0.96) | 0.05 | 0 | 0% | 0.000 (0.000–0.086) | 0.000 | yes |
| ANCHOR_fused | 0.951 (0.85–1.00) | 0.10 | 1 | 20% | 0.000 (0.000–0.086) | 0.000 | yes |
| ANCHOR_fused | 0.951 (0.85–1.00) | 0.05 | 1 | 20% | 0.000 (0.000–0.086) | 0.000 | yes |

QC deferral (warped-VOI Dice < 0.1, C1) at α = 0.10: B1_ftv_T3 FNR 0.073; B1_ftv_T3_pch FNR 0.098; B2_multifeature_subtype FNR 0.098; ANCHOR_tab_bed FNR 0.024; ANCHOR_tab_core FNR 0.000; B3_radiomics FNR 0.024; anchor FNR 0.049; b5_t3 FNR 0.024; ANCHOR_fused FNR 0.000.
