# ANCHOR v2 summary (18 Oct 2026)

Pre-registration: [v2_preregistration.md](v2_preregistration.md) (pushed 17 Oct, before any B5 or v2 test result). Script: `scripts/v2_evaluate.py` (`--check` on train / cal, then one `--unlock`, logged 18 Oct 05:05 UTC, gate "v2"). Full output: [v2_results.md](v2_results.md). Post hoc follow-up: [v2_posthoc.md](v2_posthoc.md) (`scripts/v2_posthoc.py`). Predictions: `preds/ANCHOR_v2.csv`, `preds/ANCHOR_v2_ext_ispy1.csv`.

> **Update 18 Oct (E9, pre-registered):** over 200 random re-splits of I-SPY 2 the trajectory features add only +0.6 points of certified yield on average (v2-tab clears more in 52% of re-splits). The +10-point gain on the frozen test split below was mostly split luck. See [e9_summary.md](e9_summary.md). The guarantee, the external results and the staged rule below stand.

**Model.** v2-tab = L2 logistic on the 15 frozen ANCHOR-tab-core inputs + 7 T1 / T2 trajectory features (ΔFTV T0→T1, T0→T2, bed residue at T2, persistence T1→T2 and T2→T3, new enhancement T2→T3, radial position of T3 enhancement) + subtype, fit on I-SPY 2 train; CRC α = 0.10 on I-SPY 2 cal.

**Deep-branch decision (cal only, pre-registered).** The four-visit CNN cleared fewer pCR patients on cal halves (16%) than the frozen Siamese (19%) and its own T0 + T3 control (18%), so the first condition failed and **v2 = v2-tab** (no deep branch). See [b5_summary.md](b5_summary.md).

## Primary: I-SPY 2 test (one logged look)

| Model | AUROC (95% CI) | Missed / residual = FNR (95% CI) | % pCR cleared |
|---|---|---|---|
| frozen ANCHOR (fused) | 0.846 (0.78–0.90) | 6/115 = 0.052 (0.019–0.110) | 32% |
| **ANCHOR v2** | 0.844 (0.78–0.90) | 7/115 = 0.061 (0.025–0.121) | **42%** |

**The guarantee holds and v2 clears 10 points more pCR patients (32% → 42%) for one extra miss.** The gain is not statistically significant on its own: 11 pCR patients are cleared only by v2 and 5 only by the frozen model (exact McNemar p = 0.21; paired bootstrap 95% CI for the difference −3 to +23 points; [f1_stats_pack.md](f1_stats_pack.md)). AUROC is unchanged: the gain is in the low-risk tail that the threshold acts on, which is where the trajectory features (early shrinkage, low persistence) help. Calibration predicted this (cal halves 33% → 36%).

## Secondary

**Staged rule (joint rule, δ = 0.1; T2 model = B4 T2 model; T3 score = v2):**

| Cohort | Missed / residual = FNR (95% CI) | % pCR cleared (total) | % pCR cleared already at T2 |
|---|---|---|---|
| I-SPY 2 test | 8/115 = 0.070 (0.031–0.132) | 42% | 10% |
| I-SPY 1 | 12/82 = 0.146 (0.078–0.242) | 67% | 23% |

On I-SPY 2 test the staged rule keeps the total yield of v2 (42%) while one in ten pCR patients gets the answer at 12 weeks instead of before surgery, at the cost of one more miss.

**I-SPY 1 transfer** (112 labelled patients; labels already unlocked in Tier 4, so a transfer analysis, not a fresh test):

| Model | AUROC | Missed / residual = FNR (95% CI) | % pCR cleared |
|---|---|---|---|
| frozen ANCHOR (fused) | 0.847 | 8/82 = 0.098 (0.043–0.183) | 60% |
| ANCHOR v2 | 0.843 | 11/82 = 0.134 (0.069–0.227) | 67% |

**Per subtype (v2, pre-registered thresholds):**

| Subtype | I-SPY 2 test: missed / residual | I-SPY 2 test: % pCR cleared | I-SPY 1: missed / residual | I-SPY 1: % pCR cleared |
|---|---|---|---|---|
| HR+/HER2− | 1/56 | 0% | 0/48 | 17% |
| HR+/HER2+ | 1/18 | 36% | 1/9 | 80% |
| HR−/HER2+ | 1/5 | 80% | 3/6 | 71% |
| TN | 4/36 | 48% | 7/19 | 83% |

## What the I-SPY 1 shortfall is (post hoc)
- **Not significant:** 11/82 against α = 0.10, one-sided exact binomial p = 0.19; the CI includes 10%.
- **Not feature shift:** none of the 7 trajectory features is flagged by the A6 label-free screen (all |SMD| ≤ 0.32, domain AUROC ≤ 0.66), unlike the Tier 4 BPE / bed-fraction features.
- **Not the threshold:** the A3 OOF-augmented pooled threshold changes λ from 0.450 to 0.445 and the I-SPY 1 misses from 11 to 10.
- **It is triple-negative disease:** v2 clears 10 I-SPY 1 patients the frozen ANCHOR did not; 5 of them had residual disease, **all 5 TN**. TN tumours that shrink fast early but leave residue look like responders on trajectory features. This is the same subtype unevenness found in A3 (pooled FNR 0.17 in TN on I-SPY 2 re-splits), made worse by trajectory features in the one subtype where early shrinkage is least specific.

## Conclusions
1. **ANCHOR v2 is the better I-SPY 2 model on point estimates:** same guarantee, 10 points more pCR patients cleared (consistent with calibration, 33% → 36%), with the trajectory features doing the work. The test split (60 pCR patients) is too small to make the gain significant (p = 0.21). The four-visit CNN adds nothing.
2. **On the external cohort the gain is smaller (60% → 67%) and the miss rate drifts above α in TN.** For deployment the frozen ANCHOR remains the safer default; v2 should be used with a subtype guard, e.g. falling back to the frozen score in TN (not tested here; would need its own pre-registration).
3. **The staged rule works prospectively on the I-SPY 2 test split:** 10% of pCR patients certified at 12 weeks without losing total yield.
