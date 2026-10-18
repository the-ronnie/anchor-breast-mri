# F1 summary: statistics pack (18 Oct 2026)

Script: `scripts/f1_stats_pack.py`. It uses only predictions that were already unlocked (frozen ANCHOR, ANCHOR v2), so there is no new test look; it is logged anyway. Full output: [f1_stats_pack.md](f1_stats_pack.md). Figures: ![calibration](fig_f1_calibration.png) ![alpha](fig_f1_alpha.png)

## 1. v2 vs frozen ANCHOR, paired
On the I-SPY 2 test split, v2 clears 11 pCR patients that the frozen model does not, and the frozen model clears 5 that v2 does not.
- Yield: +10 points (paired bootstrap 95% CI −3 to +23); exact McNemar p = 0.21.
- Misses: +0.9 points (−2.6 to +4.3), p = 1.0.

On I-SPY 1:
- Yield: +6.7 points (−13 to +23), p = 0.73.
- Misses: +3.7 points (−2.4 to +9.8), p = 0.45.

**The v2 gain is consistent across calibration, test and I-SPY 1 but not significant on any single split.** It is reported as a point-estimate improvement.

## 2. Calibration
| Cohort | Model | Observed / mean predicted residual rate | Calibration intercept | Slope | Brier |
|---|---|---|---|---|---|
| I-SPY 2 test | frozen | 0.66 / 0.69 | −0.63 | 1.65 | 0.159 |
| I-SPY 2 test | v2 | 0.66 / 0.67 | −0.30 | 1.43 | 0.156 |
| I-SPY 1 | frozen | 0.73 / 0.65 | 0.31 | 1.47 | 0.150 |
| I-SPY 1 | v2 | 0.73 / 0.61 | 0.71 | 1.28 | 0.156 |
| NACT-Pilot | frozen | 0.89 / 0.84 | −1.66 | 4.13 | 0.063 |

- Both models are **under-confident**: slopes are 1.3–1.7 (above 1), so predicted risks sit too close to the middle. This comes from the L2 penalty and the stacker.
- Calibration-in-the-large follows each cohort's prevalence.
- This does not affect the guarantee, because CRC only uses the ranking of scores against a calibrated threshold. But **the score should not be shown to clinicians as an absolute risk** without local recalibration. The demo shows the decision, not a probability claim.

## 3. Operating curves: does the guarantee hold at every α?
- **I-SPY 2 test:** the realised FNR stays at or below α across 0.02–0.20 for both models, with a small step above at single points (e.g. 0.104 at α = 0.12 for frozen).
- **I-SPY 1:** the transfer holds only up to the pre-specified α = 0.10 (frozen 0.098). Above that it drifts: 0.159 at α = 0.12, 0.195 at α = 0.15, 0.329 at α = 0.20. A group of I-SPY 1 residual cases sits just above the α = 0.10 threshold, so loosening it lets them through quickly.
- **NACT-Pilot:** no misses up to α = 0.15.
- **Recommendation for deployment and the report:** use α ≤ 0.10. The external evidence supports that range only.

## 4. How precise can a subgroup FNR be?
- If 10% of n residual cases are missed, the 95% upper bound falls below 0.20 only from about 62 residual cases, and below 0.15 from about 185.
- No subtype in any of our splits or cohorts reaches 62 residual cases (the largest is HR+/HER2− with 56 per I-SPY 2 split). HER2+ subgroups have 5–18.
- **All per-subtype FNRs in the project (A3, A7, C3, S2, v2) are therefore descriptive.** Subgroup-level claims need the pooled re-split analyses (A3) or more data.
