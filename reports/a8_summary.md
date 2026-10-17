# A8 summary: three-way decision (clear / defer / surgery) with joint guarantees (17 Oct 2026)

Script: `scripts/a8_three_way.py` (laptop, seconds). Table: [a8_three_way.md](a8_three_way.md).

**Method.** ANCHOR's "unsure → defer" output was informal. Here it is a calibrated rule: clear if the fused score < λ and the 5-seed ensemble agrees (seed SD < τ); defer if the score is low but the seeds disagree; otherwise surgery. Learn-then-Test certifies (λ, τ) on I-SPY 2 cal so that, with probability ≥ 90%, the miss rate is ≤ 10% **and** the deferral rate is ≤ β (exact binomial tests, fixed-sequence over λ, Bonferroni over τ). This is a *high-probability* guarantee, stronger than CRC's guarantee in expectation.

| Rule | Cal % pCR cleared | Test FNR / % pCR cleared | I-SPY 1 FNR / % pCR cleared |
|---|---|---|---|
| CRC (expectation), reference from Tier 4 | 32% (cal halves 33%) | 0.052 / 32% | 0.098 / 60% |
| High-probability, no deferral | 22% | 0.043 / 32% | 0.073 / 50% |
| High-probability + deferral, β = 10% | 20% | 0.035 / 23% (2% deferred) | 0.073 / 23% |
| High-probability + deferral, β = 20% | 25% | 0.043 / 27% (7% deferred) | 0.098 / 33% |

## Findings
1. **The joint guarantee works**: every certified rule kept the miss rate ≤ 10% on the test split and on I-SPY 1.
2. **Deferral buys almost no yield.** Spending up to 20% of patients on "defer" raises the calibration yield only from 22% to 25% and lowers it on test and I-SPY 1, because the ensemble's disagreement is a weak signal for the misses (C6) and testing several τ values costs part of the error budget.
3. **The high-probability rule is a good safety default.** Without deferral it transfers better than CRC (I-SPY 1 FNR 0.073 vs 0.098) at a moderate yield cost (50% vs 60% of pCR cleared on I-SPY 1; same 32% on test). For deployment one can choose: CRC (more yield, guarantee on average) or high-probability (guarantee with 90% confidence).
4. Formalised three-way decisions are worth keeping in the method description, but the deferral arm should use signals that actually catch misses (registration failure, C1), not ensemble disagreement.
