# A8: three-way decision with joint high-probability guarantees (Learn-then-Test)

Clear if fused score < λ and seed SD < τ; defer if score < λ and seed SD ≥ τ; else surgery. Certified on I-SPY 2 cal (n = 173): miss rate ≤ 0.1 and deferral rate ≤ β, each with probability ≥ 1 − δ (δ = 0.1, jointly, fixed-sequence over λ × Bonferroni over τ). β = 'none' is the high-probability rule without deferral (τ = ∞).

| Deferral budget β | λ | τ (seed SD) | Cal % pCR cleared | Test: FNR (95% CI) | Test % pCR cleared | Test deferred (residual among them) | I-SPY 1: FNR (95% CI) | I-SPY 1 % pCR cleared | I-SPY 1 deferred |
|---|---|---|---|---|---|---|---|---|---|
| none | 0.441 | ∞ | 22% | 5/115 = 0.043 (0.01–0.10) | 32% | 0% (0) | 6/82 = 0.073 (0.03–0.15) | 50% | 0% |
| 0.05 | 0.431 | 0.069 | 20% | 4/115 = 0.035 (0.01–0.09) | 23% | 2% (1) | 6/82 = 0.073 (0.03–0.15) | 23% | 3% |
| 0.10 | 0.431 | 0.069 | 20% | 4/115 = 0.035 (0.01–0.09) | 23% | 2% (1) | 6/82 = 0.073 (0.03–0.15) | 23% | 3% |
| 0.20 | 0.506 | 0.053 | 25% | 5/115 = 0.043 (0.01–0.10) | 27% | 7% (2) | 8/82 = 0.098 (0.04–0.18) | 33% | 8% |
