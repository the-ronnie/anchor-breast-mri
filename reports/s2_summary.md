# S2 summary: subtype mix and the certified threshold (18 Oct 2026)

Pre-registration: [s2_preregistration.md](s2_preregistration.md), pushed before the run. Script: `scripts/s2_subtype_mix.py` (about 75 s). Full output: [s2_subtype_mix.md](s2_subtype_mix.md).

**Setup.**
- **Calibration pool:** I-SPY 2 cal + train out-of-fold scores, 456 residual cases for the fused model. No test data.
- **Two new thresholds, both using only the subtype mix (known before treatment, no outcomes needed):**
  - **Mix-weighted CRC:** reweights the calibration positives to the new hospital's expected mix of residual cases. That mix is estimated from its receptor-status mix and I-SPY 2's residual rate per subtype.
  - **Mix-robust CRC (ρ):** one threshold certified for every residual mix in which no subtype is more than ρ× as common as in the pool.

## Simulation: target subtype mixes (fused; v2 in the full output, same pattern)
Cells: mean target FNR / % pCR cleared, over 500 random halves of the pool. Bold = above α = 0.10.

| Target mix | ρ needed | pooled CRC | mix-weighted | mix-robust ρ = 1.5 | ρ = 2 | ρ = 3 |
|---|---|---|---|---|---|---|
| I-SPY 2 mix | 1.0 | 0.097 / 34% | 0.095 / 34% | 0.066 / 27% | 0.050 / 23% | 0.039 / 19% |
| TN ×2 | 1.5 | **0.111** / 34% | 0.094 / 30% | 0.078 / 26% | 0.058 / 22% | 0.045 / 17% |
| HER2+ ×2 | 1.7 | **0.114** / 38% | 0.092 / 34% | 0.075 / 31% | 0.059 / 28% | 0.046 / 23% |
| TN and HER2+ ×1.5 | 1.2 | **0.112** / 36% | 0.094 / 32% | 0.077 / 29% | 0.059 / 25% | 0.045 / 20% |
| HR+/HER2− ×1.5 | 1.2 | 0.081 / 32% | 0.095 / 36% | 0.054 / 25% | 0.041 / 21% | 0.032 / 17% |
| Indian mix (illustrative)* | 1.8 | 0.100 / 39% | 0.092 / 37% | 0.069 / 32% | 0.055 / 29% | 0.044 / 25% |

\* TN 30%, HR−/HER2+ 15%, HR+/HER2+ 13%, HR+/HER2− 42%, approximated from an Indian meta-analysis of molecular subtypes.

## External: I-SPY 1

| Threshold (fused) | Missed / residual | % pCR cleared | HR−/HER2+ missed | TN missed |
|---|---|---|---|---|
| pooled CRC (cal + OOF) | 6/82 = 0.073 | 50% | 3/6 | 2/19 |
| mix-weighted (label-free) | 7/82 = 0.085 | 53% | 3/6 | 3/19 |
| mix-robust ρ = 2 | 4/82 = 0.049 | 23% | 3/6 | 1/19 |
| mix-robust ρ = 3 | 4/82 = 0.049 | 13% | 3/6 | 1/19 |

ANCHOR v2 on I-SPY 1:
- pooled: 10/82, 67% of pCR cleared;
- mix-weighted: 11/82, 67%;
- **mix-robust ρ = 2: 6/82 = 0.073, 47%.**

NACT-Pilot: 0/41 misses under every threshold.

## Conclusions
1. **A shift in subtype mix alone breaks the pooled guarantee.** If the new population has more TN or HER2+ disease, the pooled threshold misses 11–12% instead of 10%.
2. **Mix-weighted CRC fixes it without outcomes.** It stays at 0.092–0.096 in every scenario and costs at most 4 points of yield. When the population is safer (HR+/HER2−-rich), it gives yield back (32% → 36%). Practical recipe: a new hospital plugs in its receptor-status mix.
3. **The label-free estimate of the residual mix is credible.** On I-SPY 1 the estimated residual-subtype shares matched the true ones to within 0.01–0.02 (HR+/HER2− 0.59 vs 0.59, TN 0.24 vs 0.23). So I-SPY 2's residual rate per subtype transported.
4. **Subtype mix does not explain the I-SPY 1 shortfall, as predicted before the run.** I-SPY 1 has fewer TN residual cases, so mix weighting loosens the threshold and adds one miss.
   - The misses that persist are within-subtype. **3 of the 6 HR−/HER2+ residual cancers are missed under every threshold, even ρ = 3**, so their scores are lower than almost all I-SPY 2 positives.
   - A possible reason, not tested: I-SPY 1 (2002–06) mostly predates neoadjuvant trastuzumab, so HER2+ residual disease may look different on MRI. This fits the Tier 4 finding that many misses have no visible enhancement.
5. **Mix-robust thresholds are the fallback when the mix is unknown, but they cost yield.** ρ = 2 costs about 11 points at the I-SPY 2 mix.
   - On I-SPY 1, v2 with ρ = 2 misses fewer residual cancers than the frozen ANCHOR (6/82 vs 8/82) but clears fewer pCR patients (47% vs 60%). That is a usable safety-first operating point.
