# S2 pre-registration: subtype mix and the certified threshold (written 18 Oct 2026, before any S2 result)

## Why
Misses concentrate in TN and HER2+ disease (A3, E3, v2 on I-SPY 1). Receptor subtype is known before treatment, so a new hospital knows its subtype mix without any outcomes. Two questions:
1. **Does the subtype mix explain the external shortfalls?** If the score distribution of residual-disease patients within each subtype transports, the target FNR is a mix of per-subtype FNRs, and reweighting the calibration positives by the target mix (label-free) should restore the guarantee.
2. **Can one threshold be guaranteed for any subtype mix in a range?** That would cover deployment in a population with more TN / HER2+ disease (e.g. India), without needing that population's outcomes.

Expectation stated in advance: I-SPY 1's residual patients are *more* HR+/HER2− (59% vs 49% in I-SPY 2) and less TN (23% vs 31%), so mix reweighting should loosen the threshold on I-SPY 1 and will **not** fix its TN misses. The I-SPY 1 shortfall is expected to be within-subtype shift.

## Methods
- **Calibration pool:** I-SPY 2 cal + train out-of-fold scores (as in A3), so per-subtype estimates are not tiny. No test-split data is used. The model is ANCHOR (fused); v2 is a secondary check.
- **Mix-weighted CRC (label-free):**
  - Target all-patient subtype mix p_t(g) (known from receptor status).
  - Target residual mix π_g ∝ p_t(g) · P(residual | g), with P(residual | g) from I-SPY 2 (all splits, labels of the development cohort only).
  - Weighted CRC on the pool's positives, with weights w_g = π_g / p̂_g and a test weight of max_g w_g, as in A1's `weighted_crc_threshold`.
- **Mix-robust CRC (ρ):**
  - λ_ρ is the largest λ whose worst-case weighted miss bound over all residual mixes with π_g ≤ ρ · p̂_g stays ≤ α.
  - The worst case is filled greedily by the subtypes with the highest empirical FNR at λ.
  - ρ ∈ {1 (pooled CRC), 1.5, 2, 3}; α = 0.10.
- **Simulation (validity):**
  - 500 random halves of the pool: calibrate on one half, evaluate the other half under target mixes.
  - Scenarios: I-SPY 2 mix; TN ×2; HER2+ (both) ×2; TN and HER2+ ×1.5; HR+/HER2− ×1.5; an illustrative Indian mix.
  - Indian mix: TN 30%, HR−/HER2+ 15%, HR+/HER2+ 13%, HR+/HER2− 42%, from an Indian meta-analysis (luminal A 33%, luminal B 17%, HER2-enriched 15%, TNBC 30%). Luminal B is split 4 : 13 between HR+/HER2− and HR+/HER2+ (approximate).
  - The target FNR on the evaluation half is Σ_g π_g FNR_g. The % pCR cleared reweights negatives by the scenario's all-patient mix.
- **External:** I-SPY 1 and NACT-Pilot, comparing pooled CRC, mix-weighted CRC (their observed subtype mix), and mix-robust ρ = 1.5 / 2 / 3. Report FNR (Clopper–Pearson) and % pCR cleared, overall and per subtype. Both cohorts' labels are already unlocked, so these rows are descriptive and logged as gate "s2".

## Success criteria
- Simulation: a method is valid for a scenario if the mean target FNR is ≤ α. Mix-robust ρ should be valid for every scenario inside its range, and pooled CRC should fail for TN / HER2-rich scenarios.
- The yield cost of robustness is reported as a function of ρ.
