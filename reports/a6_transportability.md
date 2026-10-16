# A6: label-free feature-transportability screen (I-SPY 2 → I-SPY 1)

Flag a feature when |SMD| > 0.5 or its univariate domain AUROC > 0.7 (I-SPY 2 all 865 vs I-SPY 1, no labels). The model is then refit on I-SPY 2 train without the flagged features, thresholded by CRC on I-SPY 2 cal (α = 0.1) and evaluated once on the 112 labelled I-SPY 1 patients.

## Screen

| Feature | I-SPY 2 median | I-SPY 1 median | SMD | Domain AUROC | Flagged | In the hand-picked exclusion |
|---|---|---|---|---|---|---|
| bed_T3_ser_mean | 0.416 | 0.663 | +1.79 | 0.90 | **yes** |  |
| bed_T3_enh_frac | 0.0338 | 0.209 | +1.18 | 0.81 | **yes** | yes |
| pch_ftv_ld_mm | -11.8 | -59.2 | -1.12 | 0.80 | **yes** |  |
| T3_ftv_sphericity | 0.309 | 0.557 | +0.99 | 0.78 | **yes** |  |
| bed_T3_washout | 0.0788 | 0.15 | +0.92 | 0.76 | **yes** |  |
| T3_ftv_ld_mm | 68.5 | 28.2 | -0.96 | 0.76 | **yes** |  |
| bed_T3_pe_mean | 16.5 | 30.1 | +0.52 | 0.70 | **yes** |  |
| T3_ftv_frac_inside_bed | 0.5 | 0.971 | +0.56 | 0.69 | **yes** |  |
| T0_ftv_sphericity | 0.248 | 0.361 | +0.65 | 0.68 | **yes** |  |
| log_T3_ftv | 0.505 | 0.124 | -0.40 | 0.66 | no |  |
| pch_ftv_ml | -95.5 | -99 | -0.08 | 0.66 | no |  |
| bed_T3_pe_p95 | 75 | 99.4 | +0.30 | 0.63 | no |  |
| T3_bpe_mean | 31.9 | 22.9 | -0.33 | 0.62 | no | yes |
| bed_resid_ftv_ml | 0.243 | 0.047 | -0.16 | 0.61 | no |  |
| bed_resid_frac_of_T0_ftv | 0.0174 | 0.00214 | -0.03 | 0.61 | no |  |
| T0_bpe_mean | 32.4 | 27.5 | -0.13 | 0.56 | no | yes |
| T0_ftv_ld_mm | 79.8 | 75 | -0.21 | 0.55 | no |  |
| log_T0_ftv | 2.72 | 2.63 | -0.03 | 0.51 | no |  |

## Effect on the external guarantee (α = 0.10)

| Model | Features | Cal AUROC | I-SPY 1 AUROC | I-SPY 1 FNR (95% CI) | % pCR cleared | NPV | Guarantee held? |
|---|---|---|---|---|---|---|---|
| ANCHOR-tab, all features (frozen spec) | 18 | 0.774 | 0.819 | 0.220 (0.136–0.325) | 70% | 0.54 | **no** |
| ANCHOR-tab-core, hand-picked exclusion (Tier 4 pre-registration) | 15 | 0.774 | 0.835 | 0.122 (0.060–0.213) | 70% | 0.68 | yes |
| ANCHOR-tab, automatic screen (drops 9) | 9 | 0.785 | 0.796 | 0.122 (0.060–0.213) | 43% | 0.57 | yes |

Reproduction check: ANCHOR-tab refit vs frozen cal scores max |diff| 5.6e-16; ANCHOR-tab-core refit vs frozen cal scores max |diff| 5.6e-16.

Flagged automatically: T3_ftv_ld_mm, T0_ftv_sphericity, T3_ftv_sphericity, pch_ftv_ld_mm, bed_T3_enh_frac, bed_T3_pe_mean, bed_T3_ser_mean, bed_T3_washout, T3_ftv_frac_inside_bed.

## Sensitivity to the flag cutoff (domain AUROC only)

| Cutoff | Features dropped | I-SPY 1 FNR (95% CI) | % pCR cleared | NPV | Held? | BPE means dropped? |
|---|---|---|---|---|---|---|
| 0.60 | 15 | 0.134 (0.069–0.227) | 37% | 0.50 | yes | yes |
| 0.65 | 11 | 0.134 (0.069–0.227) | 50% | 0.58 | yes | no |
| 0.70 | 7 | 0.134 (0.069–0.227) | 43% | 0.54 | yes | no |
| 0.75 | 6 | 0.110 (0.051–0.198) | 43% | 0.59 | yes | no |
| 0.80 | 2 | 0.134 (0.069–0.227) | 60% | 0.62 | yes | no |
| 0.85 | 1 | 0.183 (0.106–0.284) | 70% | 0.58 | **no** | no |
| 0.95 | 0 | 0.220 (0.136–0.325) | 70% | 0.54 | **no** | no |

## Which feature broke the guarantee? (post hoc, uses I-SPY 1 labels: diagnostic only)

ANCHOR-tab refit with one feature (or one group) removed at a time.

| Removed | I-SPY 1 FNR (95% CI) | % pCR cleared | Held? |
|---|---|---|---|
| nothing | 0.220 (0.136–0.325) | 70% | **no** |
| log_T0_ftv | 0.220 (0.136–0.325) | 70% | **no** |
| log_T3_ftv | 0.195 (0.116–0.297) | 70% | **no** |
| T0_ftv_ld_mm | 0.220 (0.136–0.325) | 70% | **no** |
| T3_ftv_ld_mm | 0.220 (0.136–0.325) | 70% | **no** |
| T0_ftv_sphericity | 0.183 (0.106–0.284) | 67% | **no** |
| T3_ftv_sphericity | 0.244 (0.156–0.351) | 70% | **no** |
| T0_bpe_mean | 0.171 (0.097–0.270) | 77% | yes |
| T3_bpe_mean | 0.195 (0.116–0.297) | 73% | **no** |
| pch_ftv_ml | 0.232 (0.146–0.338) | 63% | **no** |
| pch_ftv_ld_mm | 0.183 (0.106–0.284) | 67% | **no** |
| bed_resid_ftv_ml | 0.220 (0.136–0.325) | 70% | **no** |
| bed_resid_frac_of_T0_ftv | 0.207 (0.126–0.311) | 73% | **no** |
| bed_T3_enh_frac | 0.146 (0.078–0.242) | 63% | yes |
| bed_T3_pe_mean | 0.207 (0.126–0.311) | 70% | **no** |
| bed_T3_pe_p95 | 0.220 (0.136–0.325) | 70% | **no** |
| bed_T3_ser_mean | 0.183 (0.106–0.284) | 70% | **no** |
| bed_T3_washout | 0.207 (0.126–0.311) | 70% | **no** |
| T3_ftv_frac_inside_bed | 0.256 (0.166–0.364) | 60% | **no** |
| both BPE means | 0.171 (0.097–0.270) | 77% | yes |
