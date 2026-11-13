# Y6: validation of the quality-control rules on real data (post hoc, descriptive)

QC rules: see `src/anchor/qc.py` (docstring lists each rule and the report it comes from). Ranges: aggregate I-SPY 2 training percentiles (`reports/qc_ranges.json`). Q01 bed feature missing, Q02 empty bed, Q03 registration (Dice < 0.1 or unavailable), Q04 bed outside the T3 region (review), Q05 fewer than 3 phases, Q06 impossible value, Q07 voxel size outside the training range (review), Q08 value outside the training 0.5-99.5 percentile range (review), Q10 seeds straddle the threshold.

## I-SPY 2 hold-out (cal + test) (n = 348: 229 residual, 119 pCR)

- Flags fired: Q08: 34 (9.8%), Q04: 12 (3.4%), Q03: 5 (1.4%). Status: OK 307, REVIEW 36, DEFER (QC) 5.

| Rule | Residual cancers cleared (misses) | Miss rate | pCR cleared | Specificity | Patients deferred |
|---|---|---|---|---|---|
| Score only (frozen rule) | 16 / 229 | 7.0% | 38 / 119 | 31.9% | 0 of 54 cleared |
| + QC defer rules (Q01-Q06) | 15 / 229 | 6.6% | 36 / 119 | 30.3% | 3 of 54 cleared |
| + QC and seed disagreement as DEFER (opt-in, tier-3 rule) | 6 / 229 | 2.6% | 21 / 119 | 17.6% | 27 of 54 cleared |

Each rule alone (cleared patients it would defer):

| Rule | Cleared patients deferred | Misses removed | pCR lost |
|---|---|---|---|
| Q03 registration check | 3 | 1 | 2 |
| Q10 seed disagreement | 24 | 9 | 15 |

## I-SPY 1 (external) (n = 112: 82 residual, 30 pCR)

- Flags fired: Q08: 16 (14.3%), Q04: 9 (8.0%), Q03: 4 (3.6%). Status: OK 91, REVIEW 17, DEFER (QC) 4.

| Rule | Residual cancers cleared (misses) | Miss rate | pCR cleared | Specificity | Patients deferred |
|---|---|---|---|---|---|
| Score only (frozen rule) | 8 / 82 | 9.8% | 18 / 30 | 60.0% | 0 of 26 cleared |
| + QC defer rules (Q01-Q06) | 6 / 82 | 7.3% | 17 / 30 | 56.7% | 3 of 26 cleared |

Each rule alone (cleared patients it would defer):

| Rule | Cleared patients deferred | Misses removed | pCR lost |
|---|---|---|---|
| Q03 registration check | 3 | 2 | 1 |

## Reading

- **Burden.** On in-distribution I-SPY 2 hold-out data the DEFER rules fire for a small minority (see the status line above), so they can be switched on without swamping clinicians. The range check (Q08) is a REVIEW flag only: by construction about 1% of values per feature fall outside the 0.5 to 99.5 percentile range, and it separates I-SPY 1 from I-SPY 2 only weakly (about 14% vs 10% of patients), so it is a prompt to look, not a detector of a different population (that is the job of the label-free screens A6 / S2 and local recertification).
- **Benefit.** On I-SPY 1 the registration rule alone removes 2 of the 8 misses at the cost of 1 pCR patient, reproducing C1 (FNR 0.098 to 0.073); on I-SPY 2 it removes 1 of 16 for 2 pCR patients.
- **A rule that was wrong and was fixed.** The first version treated T3 sphericity above 1 as impossible and deferred 3% of in-distribution patients; the data show values up to 1.29 for tiny residual tumours (voxelisation), so the limit is now 1.5. Rules should be validated on real data before they are switched on.
- **Seed disagreement is a REVIEW note by default.** As a DEFER rule (tier 3) it defers 24 of the 54 cleared patients here for 9 of 16 misses removed (and 15 pCR patients lost); Y2 / Y2b show that this is not reliably better than random deferral of the same number (20.8% of random draws do as well). It is available as an opt-in (`seed_policy="defer"`).
