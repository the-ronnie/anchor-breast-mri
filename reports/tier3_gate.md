# Tier 3 gate (14 Oct 2026): model frozen

Full table: [tier3_ablation.md](tier3_ablation.md). Train out-of-fold and cal only; the test split was not used for any Tier 3 choice.

## Final model (pre-specified before the Siamese results existed)

**ANCHOR (fused)** is a logistic stacker on two inputs:
- the logit of **ANCHOR-tab-core** (B2 volume, shape and subtype + tumour-bed features; no cohort-specific BPE / enhancement-fraction features);
- the logit of the **Siamese 3D ResNet-18** (T0/T3 crops + bed mask, 5-seed ensemble).

Stacker coefficients (standardised logits): tab 0.868, deep 0.267, intercept 0.588.

## Results

| Model | Train OOF AUROC | Cal AUROC | DeLong p vs B2 (cal) | % of pCR cleared at α = 10% (cal half-splits) |
|---|---|---|---|---|
| B2 published-style | 0.737 | 0.734 | – | 29% |
| ANCHOR-tab-core | 0.771 | 0.774 | 0.083 | 34% |
| Siamese + bed (deep only) | 0.701 | 0.708 | 0.584 | 19% |
| **ANCHOR fused** | **0.777** | **0.786** | **0.040** | 33% |

### Ablations (deep branch)

| Comparison | Effect |
|---|---|
| Bed mask, T3-only CNN | Helps: OOF 0.663 → 0.717 |
| Bed mask, Siamese | Mixed: OOF 0.655 → 0.701, cal 0.737 → 0.708 |
| Adding T0 (Siamese vs T3 + bed) | No consistent gain (OOF 0.717 → 0.701) |

- Deep models alone clear far fewer pCR patients at the guaranteed miss rate (13–22%) than the tabular models (31–36%). Their scores separate the extremes less well.
- Fusion adds AUROC (cal 0.786; p = 0.040 vs B2) but **not** yield over ANCHOR-tab-core (33% vs 34%).

### Guarantee vs a standard cutoff (ANCHOR fused, cal)

| Threshold | FNR | % of pCR cleared |
|---|---|---|
| Youden (train OOF) | **0.307** | 75% |
| Conformal α = 10% | 0.088 | 32% |

A conventional "optimal" cutoff would miss almost a third of residual cancers. This is the main argument for the certified layer.

### Deferral

5-seed disagreement across the α = 10% threshold flags 14.5% of cal patients for deferral.

## Gate

- **Minimum:** PASSED. The model is frozen and the ablations are reported.
- **"Good" criterion** (ANCHOR yield > B2 at α = 10% in TN **and** HER2+, with the interval excluding 0): **NOT MET**.
    - TN: +6 points (−11 to +29).
    - HER2+: −4 (−36 to +29).
- Consistent with LIMA (Janse 2025): image-derived deep features add little beyond volume and subtype for the rule-out decision.
- The tumour-bed *tabular* features carry the gain (bed residual FTV is the best single feature, 0.726).

## Frozen artefacts

- Git tag `tier3-freeze`.
- `preds/ANCHOR_fused.csv`, `preds/ANCHOR_fused_seeds.csv`.
- Deep weights `~/anchor/models/{anchor,b5_t3}_seed{0-4}.pt` (Ada).
- I-SPY 1 deep scores `preds/{anchor,b5_t3}_ext_ispy1.csv` (labels still locked).

## Not run (limitations)

- Registration-variant ablation.
- Expert vs nnU-Net T0 mask ablation.
- B6 foundation encoder.
- Pretrained (MedicalNet) initialisation.
