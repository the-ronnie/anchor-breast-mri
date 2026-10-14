# Tier 3 ablation table (train OOF / cal; test untouched)

Rule-out: CRC at α = 10%, 200 random half-splits of cal (threshold on one half, evaluated on the other). Δ vs B2 = mean (2.5–97.5 percentile) of the per-split difference in % of pCR cleared.

| Model | Train OOF AUROC | Cal AUROC | DeLong p vs B2 (cal) | Mean FNR | % pCR cleared | TN: % pCR cleared (Δ vs B2) | HER2+: % pCR cleared (Δ vs B2) |
|---|---|---|---|---|---|---|---|
| Clinical only | 0.699 (0.65–0.75) | 0.704 (0.62–0.79) | 0.463 | 0.093 | 32% | 35% (+16, -11 to +42) | 49% (-10, -25 to +0) |
| B2 volume + shape + BPE + subtype | 0.737 (0.70–0.78) | 0.734 (0.66–0.81) |  | 0.092 | 29% | 19% (+0, +0 to +0) | 59% (+0, +0 to +0) |
| B3 radiomics (L1) | 0.781 (0.74–0.82) | 0.730 (0.66–0.80) | 0.908 | 0.096 | 31% | 31% (+13, -10 to +44) | 50% (-9, -40 to +18) |
| Tabular: B2 + tumour-bed features (core) | 0.771 (0.73–0.81) | 0.774 (0.70–0.85) | 0.083 | 0.098 | 34% | 20% (+2, -17 to +30) | 64% (+5, -20 to +30) |
| Tabular: B2 + tumour-bed features (all) | 0.778 (0.74–0.82) | 0.774 (0.70–0.85) | 0.067 | 0.099 | 36% | 21% (+2, -14 to +27) | 70% (+11, -10 to +33) |
| Deep: T3 only, no bed (B5) | 0.663 (0.62–0.71) | 0.720 (0.64–0.79) | 0.783 | 0.094 | 18% | 7% (-11, -33 to +8) | 30% (-29, -70 to +10) |
| Deep: T3 + bed, no T0 (no Δ) | 0.717 (0.67–0.76) | 0.742 (0.67–0.81) | 0.875 | 0.093 | 13% | 12% (-6, -31 to +14) | 20% (-39, -75 to +0) |
| Deep: Siamese T0/T3, no bed | 0.655 (0.61–0.70) | 0.737 (0.66–0.81) | 0.962 | 0.094 | 22% | 23% (+4, -27 to +33) | 22% (-37, -70 to +0) |
| Deep: Siamese T0/T3 + bed | 0.701 (0.66–0.75) | 0.708 (0.63–0.78) | 0.584 | 0.094 | 19% | 21% (+3, -25 to +27) | 15% (-44, -70 to -14) |
| **ANCHOR fused (tab-core + Siamese)** | 0.777 (0.74–0.82) | 0.786 (0.71–0.85) | 0.040 | 0.097 | 33% | 24% (+6, -11 to +29) | 55% (-4, -36 to +29) |
| ANCHOR fused (tab-all + Siamese) | 0.779 (0.74–0.82) | 0.783 (0.71–0.85) | 0.042 | 0.098 | 32% | 24% (+5, -11 to +25) | 56% (-3, -36 to +33) |

## Youden vs conformal threshold (ANCHOR fused, evaluated on cal)

| Threshold | λ | FNR | % of all cleared | % of pCR cleared |
|---|---|---|---|---|
| Youden (train OOF) | 0.710 | 0.307 | 46% | 75% |
| Conformal α = 10% (cal) | 0.476 | 0.088 | 17% | 32% |

Deferral (5-seed disagreement across the α = 10% threshold, cal): 14.5% of patients.
