# X5b: occlusion and Grad-CAM checks for the frozen Siamese

Frozen weights (2 of 5 seeds), T3 image channels occluded with 24 mm cubes (stride 12 mm). Importance = drop in P(residual).

| Case | P(residual) | Bed share of occluded slab | Occlusion importance in bed | in T3 FTV (FTV share of volume) | Most important cube → nearest T3 enhancement (mm) | ρ(CAM layer4, occlusion) | ρ(CAM layer3, occlusion) | Flip test ρ | Randomised-layer4 ρ |
|---|---|---|---|---|---|---|---|---|---|
| 157270 | 0.449 | 1.1% | 29% | 11% (1.03%) | 0 | 0.11 | 0.31 | 0.75 | 0.47 |
| 920479 | 0.011 | 1.4% | 19% | 0% (0.03%) | 9 | -0.12 | 0.25 | 0.98 | 0.05 |
| 767081 | 0.023 | 3.3% | 28% | 0% (0.00%) | nan | 0.28 | 0.55 | 0.81 | 0.21 |

Reading: occlusion importance measures what the score depends on; Grad-CAM is only a gradient approximation. A flip-test ρ near 1 means the CAM follows the anatomy; a randomised-layer ρ near 0 means it depends on the trained weights.
