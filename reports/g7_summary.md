# G7 summary: ANCHOR v2 and a TN-guarded v2 on NACT-Pilot (18 Oct 2026)

Pre-registration: [g7_preregistration.md](g7_preregistration.md), pushed before the NACT four-visit features existed.

**Setup.**
- NACT-Pilot four-visit features: Ada job 26039, 64/64 patients, 0 errors. Validation: the 44 T0 / T3 features shared with the frozen NACT run are identical.
- Script: `scripts/g7_nact_v2.py`, one logged look (gate "g7"). Full output: [g7_nact_v2.md](g7_nact_v2.md). Predictions: `preds/ANCHOR_v2_ext_nact.csv`.
- The v2 refit reproduces the unlocked v2 to 3e-16.
- Of the 46 labelled patients, 23 have T1 features and 16 have T2. NACT's schedule is short (median 93 days), so T1 / T2 are approximate.

## Primary (α = 0.10, thresholds from I-SPY 2 cal)

| Score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared |
|---|---|---|---|
| frozen ANCHOR (fused), reference | 0/41 = 0.000 (0–0.086) | held | 1/5 |
| **ANCHOR v2** | **1/41 = 0.024 (0.001–0.129)** | **held** | 3/5 |
| v2-TN-guard | 1/41 = 0.024 (0.001–0.129) | held | 1/5 |

v2's one miss is HER2-enriched (HR−/HER2+); no TN residual case was missed (0/7).

## Secondary
- **Cost of the guard** (I-SPY 2 cal halves): v2 clears 36% of pCR at mean FNR 0.100; the guard clears 31% at 0.094.
- **I-SPY 1** (descriptive, because the guard was designed from it): v2 misses 11/82 (TN 7/19), clearing 20/30 pCR. The guard misses 7/82 (TN 3/19), clearing 17/30.
- **Staged rule on NACT** (δ = 0.1, T3 score = v2): 1/41 missed; 60% of pCR cleared in total, 20% already at T2. Only 16/46 have a T2 scan, and there are only 5 pCR.

## Conclusions
1. **ANCHOR v2 passes its first fresh external test.** On NACT-Pilot it misses 1 of 41 residual cancers, inside the 10% guarantee.
   - This is a miss-rate check only. With 41 residual cases it could detect only a gross failure, as stated in the pre-registration.
   - With 5 pCR patients, the yield cannot be judged.
2. **The TN guard is not supported or refuted by NACT.** NACT has only 7 TN residual cases, and v2 missed none of them.
   - The guard's case rests on I-SPY 1, where it removes 4 of v2's 11 misses for 3 fewer pCR patients cleared, and that cohort motivated it.
   - On I-SPY 2 cal it costs 5 points of yield.
   - Recommendation: report the guard as an option for TN-heavy settings, not as the default.
3. **The staged 12-week rule transfers to a third cohort** (1 miss; 1 of the 5 pCR patients certified at T2).
