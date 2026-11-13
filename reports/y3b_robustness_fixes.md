# Y3b: fixes for the weaknesses found in Y3 (post hoc, descriptive)

Each cell: miss rate / specificity (% of pCR cleared). Threshold fixed at the unperturbed I-SPY 2 cal value of each variant (CRC α = 0.10). Target miss rate 10%.

## I-SPY 2 cal (114 residual, 59 pCR)

| Scenario | V0 standard | V1 no late phase | V2 kinetic-augmented | V3 no bed features |
|---|---|---|---|---|
| AUROC (unperturbed) | 0.774 | 0.775 | 0.788 | 0.738 |
| Unperturbed | 8.8 / 37.3 | 8.8 / 33.9 | 8.8 / 40.7 | 8.8 / 28.8 |
| SER / washout -0.2 | 7.9 / 28.8 | 8.8 / 33.9 | 9.6 / 39.0 | 8.8 / 28.8 |
| SER / washout +0.2 | 13.2 / 49.2 | 8.8 / 33.9 | 12.3 / 45.8 | 8.8 / 28.8 |
| Bed PE x0.8 | 8.8 / 35.6 | 8.8 / 32.2 | 8.8 / 39.0 | 8.8 / 28.8 |
| Bed PE x1.2 | 9.6 / 37.3 | 9.6 / 35.6 | 11.4 / 40.7 | 8.8 / 28.8 |
| All kinetics shifted (SER +0.2, PE x1.2) | 14.0 / 49.2 | 9.6 / 35.6 | 12.3 / 45.8 | 8.8 / 28.8 |

## I-SPY 2 test (115 residual, 60 pCR)

| Scenario | V0 standard | V1 no late phase | V2 kinetic-augmented | V3 no bed features |
|---|---|---|---|---|
| AUROC (unperturbed) | 0.842 | 0.845 | 0.812 | 0.787 |
| Unperturbed | 6.1 / 38.3 | 7.0 / 35.0 | 11.3 / 45.0 | 9.6 / 33.3 |
| SER / washout -0.2 | 5.2 / 33.3 | 7.0 / 35.0 | 9.6 / 41.7 | 9.6 / 33.3 |
| SER / washout +0.2 | 10.4 / 61.7 | 7.0 / 35.0 | 11.3 / 51.7 | 9.6 / 33.3 |
| Bed PE x0.8 | 6.1 / 38.3 | 6.1 / 35.0 | 8.7 / 41.7 | 9.6 / 33.3 |
| Bed PE x1.2 | 6.1 / 40.0 | 7.0 / 36.7 | 11.3 / 46.7 | 9.6 / 33.3 |
| All kinetics shifted (SER +0.2, PE x1.2) | 10.4 / 61.7 | 7.0 / 36.7 | 11.3 / 55.0 | 9.6 / 33.3 |

## I-SPY 1 (external) (82 residual, 30 pCR)

| Scenario | V0 standard | V1 no late phase | V2 kinetic-augmented | V3 no bed features |
|---|---|---|---|---|
| AUROC (unperturbed) | 0.835 | 0.834 | 0.845 | 0.810 |
| Unperturbed | 12.2 / 70.0 | 12.2 / 63.3 | 12.2 / 60.0 | 22.0 / 66.7 |
| SER / washout -0.2 | 12.2 / 60.0 | 12.2 / 63.3 | 12.2 / 56.7 | 22.0 / 66.7 |
| SER / washout +0.2 | 25.6 / 76.7 | 12.2 / 63.3 | 12.2 / 63.3 | 22.0 / 66.7 |
| Bed PE x0.8 | 12.2 / 70.0 | 12.2 / 60.0 | 11.0 / 53.3 | 22.0 / 66.7 |
| Bed PE x1.2 | 13.4 / 70.0 | 12.2 / 63.3 | 12.2 / 60.0 | 22.0 / 66.7 |
| All kinetics shifted (SER +0.2, PE x1.2) | 25.6 / 76.7 | 12.2 / 63.3 | 14.6 / 66.7 | 22.0 / 66.7 |

## Local recertification after the kinetic shift (V0, SER / washout +0.2, PE x1.2)

The threshold is re-set by CRC on m labelled local patients whose kinetics are shifted, then evaluated on the remaining local patients (mean of 200 repeats). m = 'none' is the frozen threshold.

| Cohort | m local patients | Miss rate | Specificity |
|---|---|---|---|
| I-SPY 2 test | none (frozen) | 10.4% | 61.7% |
| I-SPY 2 test | 30 | 7.3% | 37.8% |
| I-SPY 2 test | 50 | 8.8% | 47.3% |
| I-SPY 2 test | 70 | 9.1% | 48.3% |
| I-SPY 1 (external) | none (frozen) | 25.6% | 76.7% |
| I-SPY 1 (external) | 30 | 8.1% | 38.1% |
| I-SPY 1 (external) | 50 | 8.3% | 42.4% |
| I-SPY 1 (external) | 70 | 9.4% | 49.4% |

## Defer-on-missing (V0): bed features unavailable for a random 10% of patients

Option A imputes the training median (what Y3 tested); option B defers the patient (not cleared). Mean of 200 draws.

| Cohort | Option | Miss rate | Specificity | Patients deferred |
|---|---|---|---|---|
| I-SPY 2 cal | A: impute | 8.5% | 35.5% | 0 |
| I-SPY 2 cal | B: defer | 7.8% | 33.5% | 17 of 173 |
| I-SPY 2 test | A: impute | 6.0% | 37.5% | 0 |
| I-SPY 2 test | B: defer | 5.5% | 34.7% | 17 of 175 |
| I-SPY 1 (external) | A: impute | 12.7% | 68.8% | 0 |
| I-SPY 1 (external) | B: defer | 11.0% | 63.6% | 11 of 112 |

## Reading

- **Late-phase kinetic shift.** V0 miss rate with SER / washout +0.2: 25.6% on I-SPY 1 and 10.4% on the test split. V1 (no late phase): 12.2% and 7.0% (it is immune to that shift by construction) at AUROC 0.834 vs 0.835 on I-SPY 1. V2 (augmented): 12.2% and 11.3%.
- **All kinetics shifted together.** V0: 25.6% (I-SPY 1), V1: 12.2%, V2: 14.6%.
- **Local recertification** (table above) restores the miss rate near target after the shift with a few dozen labelled patients, at a specificity cost; it is the general remedy because it does not need to know the cause of the shift.
- **Choosing between the kinetic fixes.** V1 gives the same AUROC (0.834 vs 0.835 on I-SPY 1) and removes the SER / washout sensitivity, for a specificity cost of 6.7 points on I-SPY 1 and 3.3 on the test split. V2 also fixes the external shift but moves the operating point on the test split (unperturbed miss 11.3% vs 6.1%), so it is less stable. **Recommendation:** use V1 (the abbreviated-protocol model, P4) where the late phase differs in timing or is absent; otherwise keep V0 and rely on local recertification, which works whatever the cause of the shift.
- **Missing bed measurements: two different cases.** (a) *A few patients fail* (random 10%): imputing barely changes the miss rate (see the defer-on-missing table: imputing and deferring both stay close to the unperturbed miss rate), and deferring them is safe and cheap: the quality-control module defers them. (b) *The bed is unavailable for every patient* (no T0 outline): the Y3 jump (+12 points) appears, and the 'no bed' fallback V3 is **not safe**: 22.0% miss on I-SPY 1 although it meets the target on the cal and test splits (9.6% on test). The remedy is the automatic T0 outline (H1: same 8 of 82 misses on I-SPY 1 as the expert outline) with a spot check of the first cases, not a bed-free model.
- **Limits.** The kinetic shifts are synthetic and applied to features, not to images (the image-level shifts are X8); one external cohort; small samples at the threshold.
