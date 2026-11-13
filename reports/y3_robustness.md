# Y3: robustness and repeatability (FUTURE-AI Robustness 3; post hoc, descriptive)

## A. Stress tests of the tabular head (ANCHOR-tab-core, threshold fixed at its unperturbed value)

Miss rate (FNR) and specificity (% of pCR cleared). Random perturbations: mean of 200 draws. Target miss rate 10%. I-SPY 2 cal is in-sample for the threshold (paired comparison); I-SPY 2 test and I-SPY 1 are out of sample. The fused model's image-level shifts are in X8.

### I-SPY 2 cal (114 residual, 59 pCR)

| Scenario | Miss rate | Specificity | Change in miss rate |
|---|---|---|---|
| Unperturbed | 8.8% | 37.3% |  |
| FTV random error 10% | 9.2% | 37.2% | +0.4 pts |
| FTV random error 20% | 9.1% | 36.7% | +0.4 pts |
| FTV random error 30% | 9.1% | 36.3% | +0.3 pts |
| FTV systematic x0.8 | 9.6% | 37.3% | +0.9 pts |
| FTV systematic x1.25 | 8.8% | 35.6% | +0.0 pts |
| Bed enhancement x0.8 | 8.8% | 35.6% | +0.0 pts |
| Bed enhancement x1.2 | 9.6% | 37.3% | +0.9 pts |
| SER / washout -0.2 | 7.9% | 28.8% | -0.9 pts |
| SER / washout +0.2 | 13.2% | 49.2% | +4.4 pts |
| Missing: kinetics | 9.6% | 33.9% | +0.9 pts |
| Missing: bed residue | 7.9% | 22.0% | -0.9 pts |
| Missing: shape | 7.0% | 28.8% | -1.8 pts |
| Registration failure surrogate (bed features missing, 10% of patients) | 8.6% | 35.8% | -0.2 pts |

### I-SPY 2 test (115 residual, 60 pCR)

| Scenario | Miss rate | Specificity | Change in miss rate |
|---|---|---|---|
| Unperturbed | 6.1% | 38.3% |  |
| FTV random error 10% | 5.9% | 38.8% | -0.1 pts |
| FTV random error 20% | 5.9% | 38.7% | -0.2 pts |
| FTV random error 30% | 5.9% | 38.7% | -0.1 pts |
| FTV systematic x0.8 | 6.1% | 40.0% | +0.0 pts |
| FTV systematic x1.25 | 5.2% | 38.3% | -0.9 pts |
| Bed enhancement x0.8 | 6.1% | 38.3% | +0.0 pts |
| Bed enhancement x1.2 | 6.1% | 40.0% | +0.0 pts |
| SER / washout -0.2 | 5.2% | 33.3% | -0.9 pts |
| SER / washout +0.2 | 10.4% | 61.7% | +4.3 pts |
| Missing: kinetics | 7.0% | 35.0% | +0.9 pts |
| Missing: bed residue | 6.1% | 30.0% | +0.0 pts |
| Missing: shape | 7.0% | 35.0% | +0.9 pts |
| Registration failure surrogate (bed features missing, 10% of patients) | 5.9% | 37.4% | -0.2 pts |

### I-SPY 1 (external) (82 residual, 30 pCR)

| Scenario | Miss rate | Specificity | Change in miss rate |
|---|---|---|---|
| Unperturbed | 12.2% | 70.0% |  |
| FTV random error 10% | 12.5% | 70.0% | +0.3 pts |
| FTV random error 20% | 12.8% | 70.2% | +0.6 pts |
| FTV random error 30% | 13.1% | 70.4% | +0.9 pts |
| FTV systematic x0.8 | 13.4% | 70.0% | +1.2 pts |
| FTV systematic x1.25 | 12.2% | 70.0% | +0.0 pts |
| Bed enhancement x0.8 | 12.2% | 70.0% | +0.0 pts |
| Bed enhancement x1.2 | 13.4% | 70.0% | +1.2 pts |
| SER / washout -0.2 | 12.2% | 60.0% | +0.0 pts |
| SER / washout +0.2 | 25.6% | 76.7% | +13.4 pts |
| Missing: kinetics | 11.0% | 60.0% | -1.2 pts |
| Missing: bed residue | 24.4% | 70.0% | +12.2 pts |
| Missing: shape | 9.8% | 33.3% | -2.4 pts |
| Registration failure surrogate (bed features missing, 10% of patients) | 12.5% | 68.7% | +0.3 pts |

## Findings

1. **Random and systematic FTV errors are tolerated.** Volume errors of up to 30% (random) or a 0.8 / 1.25 scale shift move the external miss rate by at most 1.2 points, plausibly because the tabular head draws on the bed measurements and subtype (X5: yield comes from bed and persistence features), not only on exact volume. This was not isolated by ablation.
2. **A shift in late-phase kinetics is the main acquisition risk.** Adding 0.2 to SER and washout raises the miss rate by 13.4 points on I-SPY 1 and 4.3 on the I-SPY 2 test split (but specificity also rises, which is the usual trade). This agrees with X8 and with P4: protocols whose 'late' phase differs in timing should use the abbreviated-protocol model or re-set the threshold locally (A1).
3. **Missing bed measurements matter only when they are missing for everyone.** Replacing the bed-residue block by the training median for *every* patient raises the I-SPY 1 miss rate by 12.2 points (a site with no T0 outline); a random 10% of failures changes it by +0.3 points. Individual failures are deferred by the quality-control module (`src/anchor/qc.py`); a site without outlines needs the automatic outline (H1). Details and fixes: `reports/y3b_robustness_fixes.md`.
4. **Mitigation.** Training with FTV-volume noise did not help (table B), but volume noise was not the weakness: the weaknesses are the late-phase kinetics and the missing bed. Kinetic augmentation, a no-late-phase variant, local recertification and defer-on-missing are tested in `reports/y3b_robustness_fixes.md`.

## B. Mitigation tested: noise-augmented training

Same model trained on the train split plus 5 copies with FTV volume noise (sigma 0.2); threshold re-set on I-SPY 2 cal. This tests augmentation against the volume perturbations only; the kinetic weaknesses are addressed in Y3b:

| Cohort | Scenario | Standard | Noise-augmented |
|---|---|---|---|
| I-SPY 2 cal | Unperturbed | 8.8% / 37.3% | 8.8% / 37.3% |
| I-SPY 2 cal | FTV random error 30% | 9.1% / 36.3% | 10.5% / 40.4% |
| I-SPY 2 cal | FTV systematic x0.8 | 9.6% / 37.3% | 12.3% / 45.8% |
| I-SPY 2 cal | FTV systematic x1.25 | 8.8% / 35.6% | 7.9% / 35.6% |
| I-SPY 2 test | Unperturbed | 6.1% / 38.3% | 9.6% / 50.0% |
| I-SPY 2 test | FTV random error 30% | 5.9% / 38.7% | 9.9% / 46.2% |
| I-SPY 2 test | FTV systematic x0.8 | 6.1% / 40.0% | 10.4% / 53.3% |
| I-SPY 2 test | FTV systematic x1.25 | 5.2% / 38.3% | 9.6% / 45.0% |
| I-SPY 1 (external) | Unperturbed | 12.2% / 70.0% | 12.2% / 63.3% |
| I-SPY 1 (external) | FTV random error 30% | 13.1% / 70.4% | 13.0% / 64.4% |
| I-SPY 1 (external) | FTV systematic x0.8 | 13.4% / 70.0% | 14.6% / 66.7% |
| I-SPY 1 (external) | FTV systematic x1.25 | 12.2% / 70.0% | 9.8% / 60.0% |

(each cell: miss rate / specificity)

## C. Repeatability across training seeds (fused ANCHOR, I-SPY 2 cal + test)

- Pairwise agreement of clear / not-clear decisions between two seeds: 92.4%. Fleiss kappa across the five seeds: 0.74. Unanimous decision: 83.9% of 348 patients; the rest are the deferral band.
- The same input re-run gives the same output (the pipeline and weights are deterministic; registration is run once per patient). A scan-rescan repeatability study needs repeat acquisitions, which these data do not contain: listed as a gap in `reports/future_ai_checklist.md`.

