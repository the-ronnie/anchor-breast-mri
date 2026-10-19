# X5b summary: the CNN does use the tumour, but our Grad-CAM was misleading (19 Oct 2026)

**Trigger.** In the report's pipeline figure, the Siamese CNN's Grad-CAM was hottest *below* the tumour, with the tumour itself blue. Does the network work, or is something wrong?

**Method.** `scripts/x5b_occlusion.py`, laptop CPU. It uses the frozen weights: 2 of the 5 seeds, which reproduce Ada's per-seed scores to within 2 × 10⁻⁴. Three I-SPY 2 cases:
- 157270: residual cancer, flagged;
- 920479: residual cancer, missed;
- 767081: pCR, cleared.

It computes:
- **Occlusion:** 24 mm cubes of the T3 image channels are blanked (stride 12 mm, in the slab around the tumour bed), and importance is the drop in P(residual). This measures directly what the score depends on.
- **Grad-CAM:** at layer4 (a 6 × 6 × 6 grid, 16 mm cells) and layer3 (12³, 8 mm cells).
- **Two standard sanity checks** for saliency maps (Adebayo et al. 2018):
  - a flip test (the map of a mirrored scan should mirror);
  - a randomisation test (re-initialising the layer should destroy the map).

Full table: [x5b_occlusion.md](x5b_occlusion.md). The occlusion and Grad-CAM values reproduced exactly in a second run of 157270. Figure: ![occlusion](fig_x5b_occlusion.png)

## Results
| Case | Bed share of occluded volume | Occlusion importance inside the bed | Most important cube → nearest residual enhancement | ρ(Grad-CAM layer4, occlusion) |
|---|---|---|---|---|
| 157270 (residual, flagged) | 1.1% | **29%** | **0 mm** | 0.11 |
| 920479 (residual, missed) | 1.4% | **19%** | 9 mm | −0.12 |
| 767081 (pCR, cleared) | 3.3% | **28%** | – | 0.28 |

## Conclusions
1. **The network works as intended.**
   - The tumour bed holds 1–3% of the volume but 19–29% of what the score depends on: 8–26× enrichment.
   - For the flagged residual cancer, the single most important region is centred on the residual enhancement.
2. **Grad-CAM at layer4 is not a faithful explanation of this network.**
   - It barely agrees with occlusion (ρ −0.12 to 0.28).
   - The randomisation test was inconclusive: one random re-initialisation per run, giving ρ 0.47 and −0.11 for the same case in two runs. It is not used as evidence.
   - Its 16 mm cells are as large as the residual tumours, so its hot spot can sit a cell away from the tumour. The layer3 version is no better.
   - This is a known failure mode of Grad-CAM on small structures in coarse 3D feature maps. **No bug** was found in our implementation: the branch, gradient order and axes are correct, and the flip test is 0.75–0.98.
3. **Corrections to earlier claims.**
   - X5 said the CNN's attention is "only moderately focused on the tumour bed (1.5–2.6× chance)" and that "most of the network's attention is on the tissue around the bed". That came from Grad-CAM and is withdrawn.
   - X5's *occlusion* finding stands: blanking the whole bed raised P(residual) in cleared patients and not in flagged ones.
   - The pipeline figure and the demo should show occlusion maps, not Grad-CAM.
4. **What does not change.** The CNN adds AUROC but little certified yield (Tier 3, B5, X6). It uses the right region; the region simply carries little information beyond what the tabular tumour-bed features already measure.

**Limitations.** Three cases; 2 of 5 seeds; the occlusion grid is 24 mm cubes with a 12 mm stride. The 9-case GPU run below (5 seeds) confirms the pattern; a full-cohort occlusion study would make it quantitative.

## All 9 demo cases, 5 seeds, GPU (Ada job 28957)
| Case | P(residual) | Bed share of occluded volume | Occlusion importance inside the bed | Top cube → nearest T3 enhancement (mm) | ρ(Grad-CAM layer4, occlusion) | Grad-CAM flip test |
|---|---|---|---|---|---|---|
| 767081 (pCR, cleared) | 0.094 | 3.3% | 27% | – | 0.58 | 0.49 |
| 755914 (pCR, cleared) | 0.119 | 1.5% | 18% | 16 | 0.05 | 0.30 |
| 157270 (residual, flagged) | 0.483 | 1.1% | 30% | 0 | 0.19 | 0.75 |
| 313243 (pCR, flagged) | 0.124 | 1.1% | 19% | 15 | −0.13 | 0.28 |
| 920479 (residual, missed) | 0.052 | 1.4% | 36% | 5 | −0.04 | 0.34 |
| 299840 (registration failure) | 0.157 | 0.0% | 0% | 7 | 0.05 | 0.86 |
| ISPY1_1073 (pCR, cleared) | 0.048 | 19.8% | 45% | – | 0.51 | 0.68 |
| UCSF-BR-62 (pCR) | 0.437 | 14.2% | 50% | 31 | 0.17 | 0.49 |
| UCSF-BR-49 (residual, flagged) | 0.074 | 7.3% | 29% | 5 | 0.11 | 0.79 |

- **Every case with a tumour bed inside the crop** puts 18–50% of the score's sensitivity in the bed, which is 1–20% of the volume.
- 299840 is the registration failure: its bed lies outside the crop, as the deferral rule anticipates.
- With 5 seeds the Grad-CAM flip test falls to 0.28–0.86, so Grad-CAM is even less stable than the 2-seed run suggested.
- These occlusion maps replace Grad-CAM in the demo app (`app/demo_cases`) and in the report figures.
