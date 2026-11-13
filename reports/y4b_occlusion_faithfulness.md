# Y4b: faithfulness of the CNN occlusion maps (FUTURE-AI Explainability 2; post hoc, descriptive)

Frozen 5-seed Siamese, 60 I-SPY 2 **calibration** patients (30 residual, 30 pCR; no test patients). For each patient the cubes of the occlusion map are ranked; **deletion** blanks the top-k cubes (k = 1 to 32) and records P(residual); **insertion** blanks the whole slab and restores the top-k. Controls: reverse order (bottom) and the mean of 6 random orders of the same cubes. Summary per patient = mean over k (area under the curve). Deletion: a faithful map lowers P **more** than random. Insertion: it restores P **faster** than random.

| Test | Mean P: top order | random orders | bottom order | Top better than random by (95% CI) | Wilcoxon p | Patients where top beats random | Top vs bottom |
|---|---|---|---|---|---|---|---|
| Deletion | 0.137 | 0.245 | 0.343 | +0.109 (+0.087 to +0.131) | 1.6e-11 | 100% | +0.206 |
| Insertion | 0.322 | 0.211 | 0.169 | +0.111 (+0.092 to +0.131) | 1.6e-11 | 100% | +0.153 |

### By outcome (deletion and insertion advantage over random, mean)

| Group | n | Deletion advantage | Insertion advantage |
|---|---|---|---|
| residual disease | 30 | +0.144 | +0.139 |
| pCR | 30 | +0.073 | +0.083 |

## Is the importance concentrated in the tumour bed? (extends X5b from 9 to 60 patients)

- Bed share of the occluded slab: median 2.8% (IQR 1.8-4.7); share of positive importance inside the bed: median 34% (IQR 29-42).
- Enrichment (importance share / volume share): mean 12.4x (bootstrap 95% CI 10.9 to 13.9); above 1 in 100% of patients.
- Mean P(residual) with the whole slab blanked: 0.186 vs 0.242 unblanked.

## Reading

- **The maps are faithful to the network.** Deleting the cubes ranked most important lowers the CNN's P(residual) by 0.109 more than deleting random cubes (95% CI 0.087 to 0.131) and restoring them raises it by 0.111 more; the top order beats the random order in 60 of 60 patients for deletion and 60 of 60 for insertion, and the reverse order is the worst. The advantage is larger in residual-disease patients (0.144) than in pCR patients (0.073).
- **The network relies on the tumour bed.** The bed is 2.8% of the occluded slab but carries 34% of the positive importance (about 12x enrichment in every patient), extending X5b from 9 to 60 patients.
- **What this does not show.** (1) It tests faithfulness to the network's own response, not that the highlighted region is clinically the right one; that needs clinicians. (2) The ranking and the test use the same occlusion operation, so some agreement is expected; a second fill value (blur or noise) was not tried. (3) Blanking is out of distribution, so effects are not monotone: blanking the whole slab gives P = 0.186, higher than deleting only the top-ranked cubes (0.137). (4) Calibration patients only, deep branch only (the fused score also includes the tabular head), one cohort.
- **Run details.** 60 calibration patients (30 / 30, seed 2026), 4 parallel GPU jobs on Ada, frozen 5-seed weights, 24 mm cubes with a 12 mm stride; script `scripts/y4b_occlusion_faithfulness.py` (a first version blanked nothing because of an indexing bug; it was caught by the 'all blanked equals baseline' check, fixed and re-run with a runtime assertion).
