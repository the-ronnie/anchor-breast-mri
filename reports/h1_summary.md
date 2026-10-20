# H1 summary: ANCHOR does not need an expert tumour outline (20 Oct 2026)

Pre-registration: [round5_preregistration.md](round5_preregistration.md) (H1 section, pushed before the run). Pipeline: `python -m anchor.pipeline --prior nnunet` on Ada (`scripts/ada/ada_auto_prior.sbatch`, jobs 27795–27797). Evaluation: `scripts/h1_evaluate.py` (laptop, about 1 min). Full output: [h1_automation.md](h1_automation.md). No I-SPY 2 test data.

**Question.** The tumour bed is the expert T0 tumour outline carried forward to the T3 scan. Does ANCHOR still work when that outline comes from the MAMA-MIA nnU-Net instead, so that no human draws anything?

## How close is the automatic outline to the expert one?
| Cohort | Patients | Dice vs expert T0 mask, median (IQR) | Dice < 0.3 | Fallback to T0 FTV |
|---|---|---|---|---|
| I-SPY 2 train + cal | 690 | 0.86 (0.72–0.91) | 6% | 1 |
| I-SPY 1 | 121 | 0.83 (0.75–0.89) | 4% | 0 |
| NACT-Pilot | 64 | 0.86 (0.58–0.92) | 12% | 0 |

Pipeline time with the nnU-Net prior: median 44–66 s per patient on an Ada GPU node.

## Primary: I-SPY 2 cal (200 random halves, CRC α = 0.10, each score calibrated on its own cal scores)
| Score | Cal AUROC | Mean FNR | % pCR cleared |
|---|---|---|---|
| Expert pipeline (frozen ANCHOR) | 0.786 | 0.097 | 33% |
| **Automatic, drop-in** (frozen models unchanged) | 0.792 | 0.097 | 32% |
| Automatic, tab-core refit | 0.788 | 0.096 | 30% |
| Tabular only: expert tab-core | 0.774 | 0.098 | 34% |
| Tabular only: automatic tab-core refit | 0.775 | 0.097 | 34% |

Keeping the expert-pipeline threshold (λ = 0.476) without recalibrating: cal FNR 0.088, 27% of pCR cleared. Recalibrating on automatic scores is better and is what a fully automatic deployment would do.

## External (threshold from I-SPY 2 cal)
| Cohort · score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared |
|---|---|---|---|
| I-SPY 1 · expert | 8/82 = 0.098 (0.043–0.183) | held | 18/30 |
| I-SPY 1 · automatic, drop-in | 8/82 = 0.098 (0.043–0.183) | held | 18/30 |
| I-SPY 1 · automatic, refit | 9/82 = 0.110 (0.051–0.198) | held | 18/30 |
| NACT-Pilot · expert | 0/41 = 0.000 (0.000–0.086) | held | 1/5 |
| NACT-Pilot · automatic, drop-in | 2/41 = 0.049 (0.006–0.165) | held | 2/5 |
| NACT-Pilot · automatic, refit | 2/41 = 0.049 (0.006–0.165) | held | 3/5 |

## Pre-registered criterion
| Criterion | Drop-in | Refit |
|---|---|---|
| Cal-halves mean FNR ≤ 0.10 | 0.097 ✓ | 0.096 ✓ |
| Yield within 5 points of the expert pipeline (33%) | 32% (−1) ✓ | 30% (−3) ✓ |
| Guarantee holds externally (lower CI ≤ 0.10 on I-SPY 1 and NACT) | ✓ ✓ | ✓ ✓ |

**Both automatic versions are acceptable.** The simplest one, the drop-in (frozen models, recalibrated threshold), is as good as the expert pipeline.

## Deviation from the pre-registration
The pre-registration said the refit variant would also refit the stacker on train out-of-fold scores. It was not refit, because the Siamese train scores are in-sample (the network was trained on those patients), not out-of-fold. The frozen stacker is used for both variants. The drop-in, the main result, is unaffected.

## Caveats
- The MAMA-MIA nnU-Net was trained on all four MAMA-MIA collections, including I-SPY 1, I-SPY 2 and NACT-Pilot. Each patient's outline comes from the fold that did not train on that patient, but the network has seen other patients from the same sites and scanners. At a new hospital (MNJ) its pre-treatment outlines may be worse; the T0 Dice should be spot-checked on a few local cases (added to the H7 protocol).
- Small cohorts: NACT-Pilot's two extra misses (0 → 2 of 41) are within noise, but they are the only place the automatic pipeline did worse.
- This replaces only the T0 outline. Registration, the 5 mm bed and the crops are unchanged.

## Conclusion
ANCHOR can run fully automatically from the raw pre- and post-treatment DCE scans: the expert outline was not a hidden ingredient. This removes the "needs an expert T0 outline" limitation from the report, and makes the demo's "upload two scans → certified decision" story literally true.
