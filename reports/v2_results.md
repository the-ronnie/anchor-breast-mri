# ANCHOR v2 results

Pre-registration: [v2_preregistration.md](v2_preregistration.md).

## Train / cal (no test data)

| Score | Train OOF AUROC | Cal AUROC | Cal halves: mean FNR / % pCR cleared |
|---|---|---|---|
| frozen ANCHOR (fused) |  | 0.786 | 0.097 / 33% |
| v2-tab | 0.801 | 0.793 | 0.100 / 36% |
| deep: anchor |  | 0.708 | 0.094 / 19% |
| deep: anchor_seq |  | 0.699 | 0.091 / 16% |
| deep: anchor_t0t3_64 |  | 0.691 | 0.095 / 18% |

Deep-branch rule: anchor_seq beats both deep comparators on cal-halves yield: False; stacked v2 beats v2-tab: True → **v2 does not include the B5 deep branch**.

## Staged rule and I-SPY 1 inputs (train / cal only)

- B4 T2 model refit here: cal AUROC 0.786 (B4 reported 0.786); 167/173 cal patients have a T2 scan.
- Joint staged rule, δ = 0.1, T3 score = v2: cal halves mean FNR 0.092, 34% of pCR cleared (15% at T2).
- I-SPY 1: 112 labelled patients with inputs; v2 score finite for 112; T2 scan for 107.

## I-SPY 2 test (one logged access)

| Model | AUROC (95% CI) | Missed / residual = FNR (95% CI) | % pCR cleared |
|---|---|---|---|
| frozen ANCHOR (fused) | 0.846 (0.78–0.90) | 6/115 = 0.052 (0.019–0.110) | 32% |
| ANCHOR v2 | 0.844 (0.78–0.90) | 7/115 = 0.061 (0.025–0.121) | 42% |

Per subtype, ANCHOR v2 (I-SPY 2 test):

| Subtype | n | Missed / residual = FNR | % pCR cleared |
|---|---|---|---|
| HR+/HER2- | 68 | 1/56 = 0.018 | 0% |
| HR+/HER2+ | 29 | 1/18 = 0.056 | 36% |
| HR-/HER2+ | 15 | 1/5 = 0.200 | 80% |
| TN | 63 | 4/36 = 0.111 | 48% |

## Staged rule (secondary; joint rule, δ = 0.1, T2 model = B4 T2 model, T3 score = v2, λ from I-SPY 2 cal)

| Cohort | Missed / residual = FNR (95% CI) | % pCR cleared (total) | % pCR cleared at T2 | Patients with a T2 scan |
|---|---|---|---|---|
| I-SPY 2 test | 8/115 = 0.070 (0.031–0.132) | 42% | 10% | 166/175 |
| I-SPY 1 | 12/82 = 0.146 (0.078–0.242) | 67% | 23% | 107/112 |

## I-SPY 1 transfer (112 labelled; T1 / T2 features for 106 / 107)

| Model | AUROC | Missed / residual = FNR (95% CI) | % pCR cleared |
|---|---|---|---|
| frozen ANCHOR (fused) | 0.847 | 8/82 = 0.098 (0.043–0.183) | 60% |
| ANCHOR v2 | 0.843 | 11/82 = 0.134 (0.069–0.227) | 67% |

Per subtype, ANCHOR v2 (I-SPY 1):

| Subtype | n | Missed / residual = FNR | % pCR cleared |
|---|---|---|---|
| HR+/HER2- | 54 | 0/48 = 0.000 | 17% |
| HR+/HER2+ | 14 | 1/9 = 0.111 | 80% |
| HR-/HER2+ | 13 | 3/6 = 0.500 | 71% |
| TN | 31 | 7/19 = 0.368 | 83% |
