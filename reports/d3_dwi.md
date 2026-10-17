# D3: ADC (diffusion MRI) on top of ANCHOR-tab-core, ACRIN-6698 subset

Subset: 189 patients with T3 ADC + manual ROI (128 residual, 61 pCR; TN 59). Splits: {'train': 115, 'test': 38, 'cal': 36}.

Single-feature AUROC for residual disease (direction-free): dwi_T3_adc_mean 0.657, dwi_T3_adc_p10 0.664, dwi_T3_adc_low_frac 0.648, dwi_T3_roi_ml 0.584, dwi_pch_T3_adc_mean 0.658, dwi_T0_adc_mean 0.508.

| Model (20 × 5-fold CV over the subset) | AUROC (mean ± sd over repeats) | TN AUROC | Certified FNR | % pCR cleared | TN: % pCR cleared |
|---|---|---|---|---|---|
| frozen ANCHOR-tab-core score + subtype | 0.813 ± 0.004 | 0.741 | 0.093 | 40% | 31% |
| + ADC features | 0.816 ± 0.009 | 0.781 | 0.092 | 39% | 34% |
