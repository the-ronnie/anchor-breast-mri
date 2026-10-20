# H1: ANCHOR with an automatic tumour outline (nnU-Net T0 mask instead of the expert mask)

Pre-registration: [round5_preregistration.md](round5_preregistration.md). No I-SPY 2 test data.

## Agreement of the automatic T0 outline with the expert mask (I-SPY 2 train + cal)

Patients: 690; prior used: nnunet_T0 689, nnunet_empty->T0_FTV 1. Dice vs expert: median 0.86 (IQR 0.72–0.91); Dice < 0.3 in 6%.

## Primary: I-SPY 2 cal (same patients; each score calibrated on its own cal scores)

| Score | Cal AUROC | Cal halves: mean FNR | Cal halves: % pCR cleared |
|---|---|---|---|
| expert pipeline (frozen ANCHOR) | 0.786 | 0.097 | 33% |
| automatic, drop-in (frozen models) | 0.792 | 0.097 | 32% |
| automatic, tab-core refit | 0.788 | 0.096 | 30% |
| tabular only: expert tab-core | 0.774 | 0.098 | 34% |
| tabular only: automatic tab-core refit | 0.775 | 0.097 | 34% |

Drop-in without recalibration (frozen λ = 0.476 on automatic scores): cal FNR 0.088, 27% of pCR cleared.

## External (threshold from I-SPY 2 cal, each score its own)

| Cohort · score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared |
|---|---|---|---|
| I-SPY 1 · expert pipeline | 8/82 = 0.098 (0.043–0.183) | held | 18/30 |
| I-SPY 1 · automatic, drop-in | 8/82 = 0.098 (0.043–0.183) | held | 18/30 |
| I-SPY 1 · automatic, tab-core refit | 9/82 = 0.110 (0.051–0.198) | held | 18/30 |
| NACT-Pilot · expert pipeline | 0/41 = 0.000 (0.000–0.086) | held | 1/5 |
| NACT-Pilot · automatic, drop-in | 2/41 = 0.049 (0.006–0.165) | held | 2/5 |
| NACT-Pilot · automatic, tab-core refit | 2/41 = 0.049 (0.006–0.165) | held | 3/5 |
