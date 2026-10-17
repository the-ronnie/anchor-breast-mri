# C6 + D3 summary: can uncertainty signals or diffusion MRI catch the dangerous misses? (17 Oct 2026)

Scripts: `scripts/c6_deferral_signals.py`, `src/anchor/dwi.py` (Ada, 231 / 231 patients, 0 errors), `scripts/d3_dwi_eval.py`. Tables: [c6_deferral_signals.md](c6_deferral_signals.md), [d3_dwi.md](d3_dwi.md).

## C6: which label-free signals pick out the residual cancers that ANCHOR clears?
Among patients cleared by ANCHOR (fused, α = 10%), the top 10–30% by each signal are deferred; we count misses removed vs pCR patients lost, against random deferral.

| Cohort (cleared / of whom residual) | Best signal | Top 10% deferred: misses removed / pCR lost | Random |
|---|---|---|---|
| I-SPY 2 cal + test (54 / 16) | seed disagreement; distance to threshold | 3 / 3 (both) | 1.6 / 3.8 |
| I-SPY 1 (26 / 8) | registration failure | 2 / 1 (top 30%: 4 / 4) | 0.8 / 1.8 |
| NACT-Pilot (1 / 0) | — (only one patient cleared) | — | — |

- **No single signal works everywhere.** Inside I-SPY 2, the ensemble's own uncertainty (seed disagreement, closeness to the threshold) concentrates the misses about 2× better than chance; on I-SPY 1 seed disagreement catches none of the 8 misses, and registration failure is the only useful signal (consistent with C1).
- **Distribution distance (Mahalanobis on the inputs) and the "scattered enhancement" pattern are no better than random** at these sample sizes.
- Practical rule: defer on registration failure (C1) plus seed disagreement; neither is a substitute for the biopsy step (A5). Counts are small (16 and 8 misses), so these are indications, not estimates.

## D3: does ADC (diffusion MRI) add to ANCHOR?
ACRIN-6698 ADC maps with the readers' manual whole-tumour ROI at each visit (231 patients; 189 with T3 ADC: 128 residual, 61 pCR, 59 TN). Compared by 20 × 5-fold CV over the subset: frozen ANCHOR-tab-core score + subtype, with or without ADC features (T3 ADC mean / p10 / low-ADC fraction / ROI volume, change T0 → T3, T0 ADC).

| Model | AUROC | TN AUROC | Certified FNR | % pCR cleared | TN: % pCR cleared |
|---|---|---|---|---|---|
| ANCHOR-tab-core score + subtype | 0.813 | 0.741 | 0.093 | 40% | 31% |
| + ADC features | 0.816 | 0.781 | 0.092 | 39% | 34% |

- **ADC alone is moderate** (single-feature AUROC 0.65–0.66 at T3; pre-treatment ADC 0.51).
- **No overall gain, a small gain in triple-negative disease** (TN AUROC +0.04, TN yield +3 points), the subtype where our misses concentrate and where the literature reports ADC to help. With 59 TN patients this is suggestive only.
- DWI exists only for the ACRIN-6698 subset (22% of the cohort), so it cannot be a general model input; it is a candidate add-on for TN patients where DWI is acquired.
