# B1–B4: four-visit analyses

Patients with four-visit features: 865 (T1 850, T2 826; train 517 / cal 173 / test 175).

## B3: segmentation shift across visits (MAMA-MIA nnU-Net, held-out folds)

Share of patients with a non-empty nnU-Net prediction (> 0.1 mL) and median Dice vs the UCSF FTV, per visit.

| Visit | pCR: n | pCR: non-empty | residual: non-empty | median Dice vs FTV (all) | median predicted mL in pCR |
|---|---|---|---|---|---|
| T0 | 294 | 100% | 100% | 0.640 | 8.75 |
| T1 | 289 | 96% | 100% | 0.494 | 5.48 |
| T2 | 281 | 93% | 96% | 0.081 | 3.73 |
| T3 | 294 | 90% | 95% | 0.008 | 3.40 |

## B1: tumour trajectories

Median FTV (mL) per visit by response.

| Group | n | T0 | T1 | T2 | T3 |
|---|---|---|---|---|---|
| pCR | 294 | 10.64 | 3.52 | 0.69 | 0.27 |
| residual | 571 | 15.72 | 8.71 | 2.17 | 0.93 |

Single-feature AUROC for residual disease (direction-free; all patients with the feature).

| Feature | n | AUROC |
|---|---|---|
| T0 FTV | 865 | 0.588 |
| ΔFTV T0→T1 (%) | 850 | 0.676 |
| ΔFTV T0→T2 (%) | 826 | 0.686 |
| ΔFTV T0→T3 (%) | 865 | 0.686 |
| FTV at T2 | 826 | 0.694 |
| FTV at T3 | 865 | 0.691 |
| bed residue T1 (mL) | 850 | 0.678 |
| bed residue T2 (mL) | 826 | 0.717 |
| bed residue T3, chained (mL) | 865 | 0.737 |
| bed residue T3, direct (mL) | 865 | 0.737 |
| persistence T1→T2 | 798 | 0.676 |
| persistence T2→T3 | 778 | 0.714 |

Trajectory phenotypes (k-means, k = 4, on rel_T1, rel_T2, rel_T3, chg12_persist, chg23_persist; 761 patients with all four visits).

| Phenotype | n | median rel. FTV T1 / T2 / T3 (log ratio vs T0) | pCR rate | HR+/HER2- | HR+/HER2+ | HR-/HER2+ | TN |
|---|---|---|---|---|---|---|---|
| 0 | 175 | -1.38 / -2.41 / -2.52 | 46% | 33% | 27% | 14% | 26% |
| 1 | 223 | -0.51 / -1.82 / -2.34 | 28% | 46% | 12% | 4% | 37% |
| 2 | 197 | -0.54 / -1.28 / -1.41 | 42% | 38% | 18% | 8% | 36% |
| 3 | 166 | -0.13 / -0.43 / -1.22 | 9% | 48% | 11% | 4% | 37% |

ANCHOR's wrongly cleared I-SPY 2 test patients with all four visits: 4 → phenotypes {0: 1, 1: 1, 2: 1, 3: 1}.

## B2: shrinkage pattern and spatial change

Single-feature AUROC for residual disease (train + cal; features with ≥ 200 patients), top 12.

| Feature | n | AUROC |
|---|---|---|
| chg23_dice | 650 | 0.717 |
| chg23_persist | 621 | 0.712 |
| chg12_dice | 650 | 0.690 |
| chg12_persist | 634 | 0.680 |
| pat3_inside_r0 | 641 | 0.679 |
| pat3_radial_mean | 641 | 0.673 |
| chg23_new_frac | 621 | 0.651 |
| pat2_disp | 639 | 0.642 |
| pat3_radial_p90 | 641 | 0.641 |
| chg01_dice | 680 | 0.637 |
| pat3_disp | 641 | 0.632 |
| chg12_new_frac | 634 | 0.631 |

ANCHOR-cleared patients in cal + test (λ = 0.476): 54 (16 residual). Median pattern features, cleared residual vs cleared pCR:

| Feature | cleared residual | cleared pCR |
|---|---|---|
| pat3_radial_mean | 3.443 | 2.647 |
| pat3_inside_r0 | 0.000 | 0.000 |
| pat3_hull_ratio | 0.017 | 0.013 |
| pat3_disp | 3.360 | 3.633 |
| chg23_new_frac | 0.266 | 0.244 |
| chg23_persist | 0.097 | 0.019 |
| T3_ftv_ncomp | 12.000 | 11.500 |
| bed3d_resid_ftv_ml | 0.000 | 0.000 |

## B4: staged certification (certify at T2, otherwise wait for T3)

T2 model: logistic on log_T0_ftv, log_T1_ftv, log_T2_ftv, pch1_ftv_ml, pch2_ftv_ml, T2_ftv_ld_mm, bed2_resid_ftv_ml, bed2_resid_frac_of_T0_ftv, bed2_pe_mean, bed2_ser_mean, chg12_persist, pat2_radial_mean + subtype (train patients with T2). T2-model AUROC: cal 0.786, test 0.815. Total FNR ≤ α₂ + α₃ by the union bound.

| α₂ (T2) | α₃ (T3) | Cal halves: mean FNR | Cal halves: % pCR cleared (at T2) | Test: FNR (95% CI) | Test: % pCR cleared (at T2) |
|---|---|---|---|---|---|
| 0.00 | 0.10 | 0.097 | 33% (0%) | 0.052 (0.02–0.11) | 32% (0%) |
| 0.02 | 0.08 | 0.076 | 26% (5%) | 0.052 (0.02–0.11) | 33% (3%) |
| 0.03 | 0.07 | 0.068 | 23% (6%) | 0.043 (0.01–0.10) | 33% (3%) |
| 0.05 | 0.05 | 0.060 | 21% (12%) | 0.052 (0.02–0.11) | 30% (10%) |

Joint staged rule (one parameter λ; clear at T2 if s₂ < λ − δ, otherwise at T3 if fused < λ; CRC on the combined miss indicator controls the total FNR at α = 0.10 without a union bound). δ = ∞ is the T3-only rule.

| δ | Cal halves: mean FNR | Cal halves: % pCR cleared (at T2) | Test: FNR (95% CI) | Test: % pCR cleared (at T2) |
|---|---|---|---|---|
| inf | 0.092 | 32% (0%) | 0.052 (0.02–0.11) | 32% (0%) |
| 0.3 | 0.088 | 31% (0%) | 0.052 (0.02–0.11) | 32% (0%) |
| 0.2 | 0.094 | 31% (7%) | 0.052 (0.02–0.11) | 33% (3%) |
| 0.1 | 0.095 | 29% (18%) | 0.052 (0.02–0.11) | 35% (10%) |
| 0.0 | 0.097 | 27% (24%) | 0.026 (0.01–0.07) | 25% (15%) |

T3 tabular model with vs without trajectory features (logistic, fit on train; CRC α = 0.10 on cal).

| Inputs | Cal AUROC | Cal halves: mean FNR | Cal halves: % pCR cleared | Test AUROC | Test FNR | Test % pCR cleared |
|---|---|---|---|---|---|---|
| frozen ANCHOR-tab-core inputs (T0 + T3) | 0.774 | 0.098 | 34% | 0.842 | 0.061 | 38% |
| same + T1 / T2 trajectory | 0.793 | 0.100 | 36% | 0.844 | 0.061 | 42% |

