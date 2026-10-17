# A7 summary: do subtype-aware models fix the uneven protection in TN and HER2+? (17 Oct 2026)

Script: `scripts/a7_subtype_models.py` (laptop, ~1 min). Table: [a7_subtype_models.md](a7_subtype_models.md).

With the pooled ANCHOR-tab-core model the realised miss rate is ≈ 0.18 in TN and ≈ 0.16 in HER2+ but ≈ 0.01 in HR+/HER2− (A3, C5). Here the *model* rather than the threshold is made subtype-aware, keeping one pooled CRC threshold (α = 10%): (a) feature × TN and feature × HER2+ interactions, (b) separate models for HR+/HER2−, HER2+ and TN.

| Model | Cal AUROC | Re-splits FNR: TN / HER2+ / HR+/HER2− | % pCR cleared: TN / HER2+ | I-SPY 1 missed (all) |
|---|---|---|---|---|
| pooled (reference) | 0.774 | 0.177 / 0.164 / 0.013 | 41% / 64% | 10 / 82 |
| interactions | 0.784 | 0.192 / 0.171 / 0.006 | 47% / 65% | 12 / 82 |
| separate models | 0.768 | 0.152 / 0.119 / 0.053 | 39% / 46% | 14 / 82 |

## Findings
1. **Interactions make it slightly worse** in TN and HER2+ (more clearing, more misses) despite a marginally higher AUROC.
2. **Separate models trade, they do not fix**: TN / HER2+ miss rates fall a little (0.15 / 0.12) only because fewer HER2+ pCR patients are cleared (64% → 46%), while misses move into HR+/HER2− (0.013 → 0.053) and transfer to I-SPY 1 gets worse (14 vs 10 missed).
3. **Conclusion:** the uneven protection is not a modelling artefact. In TN and HER2+ disease the post-NAC DCE signal separates residual disease from pCR less well, and the honest options are per-subtype reporting, a lower α for those subtypes, the biopsy step (A5), or extra information (ADC helped TN a little, D3; trajectory features, B).
