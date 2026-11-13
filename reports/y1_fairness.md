# Y1: fairness evaluation of the rule-out (FUTURE-AI Fairness 3; post hoc, descriptive)

I-SPY 2 cal + test pooled (n = 347); 200 random 50/50 re-splits; threshold = CRC α = 0.10 on one half, metrics on the other half (out of sample), pooled over repeats. Frozen ANCHOR scores. Sex/gender cannot be analysed (all patients are female). **TPR** = sensitivity (equal opportunity); **FPR** = 1 − specificity; equalised odds asks for equal TPR *and* FPR; **clearing rate** = share of all patients cleared (statistical parity). Groups with fewer than 25 residual-disease patients are shown but flagged 'small' and excluded from the gaps. Treatment arm is partly confounded with subtype (for example neratinib and trastuzumab arms are HER2+).

## subtype

| Group | Patients | Residual | Sensitivity (TPR) | Miss rate (FNR) | Specificity | FPR | Clearing rate | |
|---|---|---|---|---|---|---|---|---|
| HR+/HER2- | 135 | 111 | 98.3% | 1.7% | 15.6% | 84.4% | 4.2% |  |
| TN | 126 | 72 | 82.8% | 17.2% | 46.4% | 53.6% | 29.7% |  |
| HR+/HER2+ | 56 | 35 | 88.5% | 11.5% | 29.9% | 70.1% | 18.2% |  |
| HR-/HER2+ | 30 | 10 | 64.7% | 35.3% | 90.0% | 10.0% | 71.7% | small |

## age_band

| Group | Patients | Residual | Sensitivity (TPR) | Miss rate (FNR) | Specificity | FPR | Clearing rate | |
|---|---|---|---|---|---|---|---|---|
| 50-59 | 117 | 80 | 94.3% | 5.7% | 49.7% | 50.3% | 19.4% |  |
| 40-49 | 100 | 60 | 88.9% | 11.1% | 36.9% | 63.1% | 21.4% |  |
| <40 | 79 | 52 | 93.4% | 6.6% | 49.6% | 50.4% | 21.1% |  |
| 60+ | 51 | 36 | 80.5% | 19.5% | 43.2% | 56.8% | 26.3% |  |

## race_group

| Group | Patients | Residual | Sensitivity (TPR) | Miss rate (FNR) | Specificity | FPR | Clearing rate | |
|---|---|---|---|---|---|---|---|---|
| White | 281 | 182 | 89.9% | 10.1% | 43.7% | 56.3% | 21.8% |  |
| Black | 43 | 31 | 93.1% | 6.9% | 56.5% | 43.5% | 20.4% |  |
| Asian | 16 | 11 | 88.5% | 11.5% | 22.8% | 77.2% | 14.9% | small |
| Multiple | 4 | 3 | 100.0% | 0.0% | 100.0% | 0.0% | 21.1% | small |
| Other/unknown | 3 | 1 | 100.0% | 0.0% | 46.6% | 53.4% | 31.2% | small |

## vendor

| Group | Patients | Residual | Sensitivity (TPR) | Miss rate (FNR) | Specificity | FPR | Clearing rate | |
|---|---|---|---|---|---|---|---|---|
| GE | 221 | 141 | 93.9% | 6.1% | 42.8% | 57.2% | 19.3% |  |
| Siemens | 86 | 60 | 85.2% | 14.8% | 52.7% | 47.3% | 26.1% |  |
| Philips | 40 | 27 | 84.5% | 15.5% | 38.8% | 61.2% | 23.0% |  |

## hispanic

| Group | Patients | Residual | Sensitivity (TPR) | Miss rate (FNR) | Specificity | FPR | Clearing rate | |
|---|---|---|---|---|---|---|---|---|
| Not Hispanic or Latino | 305 | 202 | 89.8% | 10.2% | 45.7% | 54.3% | 22.1% |  |
| Hispanic or Latino | 42 | 26 | 96.0% | 4.0% | 37.3% | 62.7% | 16.4% |  |

## arm

| Group | Patients | Residual | Sensitivity (TPR) | Miss rate (FNR) | Specificity | FPR | Clearing rate | |
|---|---|---|---|---|---|---|---|---|
| Paclitaxel | 61 | 50 | 86.0% | 14.0% | 48.5% | 51.5% | 20.1% |  |
| Paclitaxel + Ganitumab | 45 | 37 | 97.0% | 3.0% | 24.0% | 76.0% | 6.8% |  |
| Paclitaxel + AMG 386 | 44 | 30 | 94.1% | 5.9% | 27.9% | 72.1% | 12.9% |  |
| Paclitaxel + Neratinib | 42 | 27 | 85.4% | 14.6% | 61.8% | 38.2% | 31.0% |  |
| Paclitaxel + Ganetespib | 30 | 20 | 92.4% | 7.6% | 50.3% | 49.7% | 22.0% | small |
| Paclitaxel + Pembrolizumab | 27 | 11 | 100.0% | 0.0% | 22.3% | 77.7% | 13.2% | small |
| Paclitaxel + ABT 888 + Carboplatin | 23 | 15 | 93.1% | 6.9% | 46.1% | 53.9% | 20.6% | small |
| Paclitaxel + MK-2206 | 18 | 12 | 93.3% | 6.7% | 37.4% | 62.6% | 16.6% | small |
| Paclitaxel + Pertuzumab + Trastuzumab | 16 | 7 | 84.4% | 15.6% | 39.6% | 60.4% | 28.9% | small |
| T-DM1 + Pertuzumab | 15 | 5 | 71.4% | 28.6% | 66.1% | 33.9% | 53.3% | small |
| Paclitaxel + MK-2206 + Trastuzumab | 11 | 5 | 95.0% | 5.0% | 83.6% | 16.4% | 47.2% | small |
| Paclitaxel + Trastuzumab | 9 | 5 | 84.9% | 15.1% | 78.3% | 21.7% | 42.1% | small |
| Paclitaxel + AMG 386 + Trastuzumab | 6 | 4 | 74.6% | 25.4% | 0.0% | 100.0% | 17.2% | small |

## Gaps across groups (groups with enough residual cases)

| Dimension | Groups | TPR gap (pts) | FPR gap (pts) | Parity gap (pts) | Lowest-TPR group |
|---|---|---|---|---|---|
| age_band | 4 | 13.8 | 12.8 | 6.9 | 60+ |
| arm | 4 | 11.6 | 37.8 | 24.3 | Paclitaxel + Neratinib |
| hispanic | 2 | 6.2 | 8.3 | 5.7 | Not Hispanic or Latino |
| race_group | 2 | 3.2 | 12.8 | 1.4 | White |
| subtype | 3 | 15.5 | 30.8 | 25.6 | TN |
| vendor | 3 | 9.5 | 13.9 | 6.8 | Philips |

## Mitigation tested: group-wise (Mondrian) thresholds

Same splits. A group-wise threshold is fitted per group (pooled fallback below 15 residual cases in the fitting half).

| Threshold | Overall sensitivity | Overall specificity | Subtype TPR gap | Age TPR gap |
|---|---|---|---|---|
| Pooled (frozen ANCHOR rule) | 90.5% | 44.6% | 15.5 | 13.8 |
| By subtype | 90.0% | 33.0% | 2.0 | 10.1 |
| By age band | 91.6% | 39.2% | 12.3 | 2.5 |

## Reading

1. **Protection (TPR) is uneven.** With one pooled threshold, sensitivity is lowest in triple-negative disease (82.8%), women aged 60+ (80.5%) and on Philips (84.5%) and Siemens (85.2%) scanners, and highest in HR+/HER2- disease (98.3%) and on GE scanners (93.9%). White and Black patients differ by 3.2 points in TPR; Asian patients (small group) cannot be judged.
2. **Benefit (specificity) is uneven in the opposite direction.** HR+/HER2- patients are protected best but few of those with pCR are cleared (specificity 15.6%), while triple-negative patients are cleared more often (46.4%). The pooled rule trades protection against benefit across subtypes: an equalised-odds gap, not only a sensitivity gap.
3. **Mitigation.** Group-wise thresholds nearly equalise TPR across subtypes (gap 15.5 to 2.0 points) or age bands (13.8 to 2.5 points) but cost specificity (overall 44.6% to 33.0% for subtype, 39.2% for age). This matches A3 / H2, so they are not adopted as the default; mix-weighted thresholds (S2 / H8) are the tested alternative when a site's mix differs.
4. **Residual bias is documented**, not removed: see the information leaflet, the risk register and `reports/future_ai_checklist.md` (Fairness 3). Sex/gender, income and geography cannot be assessed with these data.
