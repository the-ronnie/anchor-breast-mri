# X8: synthetic acquisition shifts (I-SPY 2 cal, frozen models)

173 cal patients (114 residual). Unperturbed deep scores reproduce preds/anchor.csv to 0.0e+00. Thresholds from the unperturbed cal scores (CRC α = 0.10), applied to the perturbed scans. Masks unchanged.

| Perturbation | Level | Fused: AUROC | Fused: FNR | Fused: % pCR cleared | Tab-core: FNR / % pCR | Deep: FNR / % pCR |
|---|---|---|---|---|---|---|
| none |  | 0.785 | 0.088 | 32% | 0.088 / 37% | 0.088 / 15% |
| noise (sd × pre-contrast sd) | 0.05 | 0.785 | 0.096 | 34% | 0.096 / 37% | 0.088 / 15% |
| noise (sd × pre-contrast sd) | 0.1 | 0.784 | 0.096 | 34% | 0.096 / 39% | 0.088 / 15% |
| noise (sd × pre-contrast sd) | 0.2 | 0.782 | 0.096 | 37% | 0.105 / 39% | 0.079 / 15% |
| slice blur (mm) | 1.5 | 0.783 | 0.079 | 27% | 0.088 / 36% | 0.061 / 14% |
| slice blur (mm) | 3.0 | 0.783 | 0.070 | 27% | 0.079 / 32% | 0.044 / 12% |
| in-plane resolution (zoom) | 0.5 | 0.782 | 0.070 | 24% | 0.088 / 34% | 0.044 / 12% |
| in-plane resolution (zoom) | 0.33 | 0.782 | 0.070 | 25% | 0.088 / 34% | 0.053 / 12% |
| enhancement strength (×) | 0.7 | 0.785 | 0.070 | 31% | 0.088 / 36% | 0.035 / 12% |
| enhancement strength (×) | 1.3 | 0.782 | 0.096 | 32% | 0.096 / 39% | 0.096 / 19% |
| late-phase timing (×) | 0.5 | 0.786 | 0.096 | 37% | 0.114 / 41% | 0.088 / 25% |
| late-phase timing (×) | 2.0 | 0.780 | 0.079 | 24% | 0.088 / 34% | 0.035 / 5% |
| bias field (amplitude) | 0.1 | 0.785 | 0.088 | 32% | 0.088 / 37% | 0.079 / 17% |
| bias field (amplitude) | 0.2 | 0.785 | 0.079 | 32% | 0.088 / 37% | 0.079 / 17% |

Bold = realised FNR above 0.15 (the guarantee is clearly broken on these patients).

