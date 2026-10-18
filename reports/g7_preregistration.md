# G7 pre-registration: ANCHOR v2 and a TN-guarded v2 on NACT-Pilot (written 18 Oct 2026, before NACT four-visit features exist)

## Why
- ANCHOR v2 (pre-registered, evaluated 18 Oct) was never applied to NACT-Pilot, because it needs T1 / T2 trajectory features.
- On I-SPY 1, all of v2's extra misses were TN ([v2_summary.md](v2_summary.md)). A guard that uses the frozen ANCHOR (fused) score in TN was suggested by that result, so I-SPY 1 cannot validate it.
- NACT-Pilot is the remaining labelled external cohort (46 labelled, 41 residual, 5 pCR). It was used once for the frozen models (E2) but never with v2 or the guard.

## Data
- Four-visit features for NACT-Pilot from `anchor.longitudinal --cohort nact` (Ada).
- T0 = visit 1 and T3 = last visit, as in the frozen pipeline. Middle visits go to T1 if they fall in the first third of the T0 → T3 interval, otherwise T2 (nearest to 0.12 / 0.55 when two compete).
- NACT's schedule is shorter than I-SPY's (median 93 days), so T1 / T2 are approximate.

## Scores (all fitted on I-SPY 2 train / calibrated on I-SPY 2 cal; nothing refit on NACT)
1. **ANCHOR v2:** exactly as unlocked on 18 Oct (`scripts/v2_evaluate.py` model; CRC α = 0.10 on I-SPY 2 cal).
2. **v2-TN-guard:** score = frozen ANCHOR (fused) score for TN patients, v2 score otherwise; one CRC threshold at α = 0.10 on I-SPY 2 cal for this combined score, which keeps the marginal guarantee.
3. **Frozen ANCHOR (fused):** reference, as in E2.
4. **Staged rule (secondary):** joint rule with δ = 0.1, B4 T2 model, T3 score = v2.

## Endpoints
- **Primary:** NACT-Pilot misses among residual cases at α = 0.10 for v2 and v2-TN-guard, with Clopper–Pearson 95% CI. The guarantee "holds" if the lower CI bound ≤ 0.10.
- **Secondary:** misses per subtype on NACT; staged-rule misses and the share of patients certified at T2; % pCR cleared (5 pCR only, so not interpretable); I-SPY 2 cal halves yield of the guard (cost of the guard); I-SPY 1 rows for the guard, labelled descriptive (the guard was motivated there).

## Power, stated in advance
- With 41 residual cases, an observed FNR of 0 gives an upper bound of 0.086, and 4 misses give 0.23. The test can detect only a gross failure.
- It cannot show that the guard is better than v2. TN residual cases on NACT are few (7 of 41).

## Not allowed after the first NACT look
No change to features, threshold rule, guard definition, α or δ; anything else is post hoc.
