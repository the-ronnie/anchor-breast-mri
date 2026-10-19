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

**Limitations.** Three cases; 2 of 5 seeds; the occlusion grid is 24 mm cubes with a 12 mm stride. A full-cohort occlusion study on Ada (GPU, 5 seeds) would make conclusion 1 quantitative across patients.
