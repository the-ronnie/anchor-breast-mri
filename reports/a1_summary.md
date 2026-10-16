# A1 summary: how many local patients does a new hospital need? (16 Oct 2026)

Script: `scripts/a1_recertify.py` (runs in ~15 s on a laptop). Full tables: [a1_recertify.md](a1_recertify.md), raw numbers: `a1_recertify.csv`, figure: ![A1](fig_a1_recertify.png)

Setup: I-SPY 1 (112 labelled patients) plays the new hospital. For m = 10–75 labelled local patients (1,000 random draws each), only the rule-out threshold is re-fitted; the frozen models are unchanged. Realised miss rate (FNR) and % of pCR patients cleared are measured on the remaining I-SPY 1 patients. Target α = 10% unless stated.

## Findings

1. **A model whose guarantee transferred needs no local data.** ANCHOR (fused) with the unchanged I-SPY 2 threshold has mean realised FNR 0.097 and clears 60% of pCR patients; adding local patients (pooled CRC) changes neither.
2. **Local-only recertification repairs a broken guarantee with about 20–30 labelled patients.** For the BPE-using models that failed externally (ANCHOR-tab FNR 0.22, B2 0.23 with the I-SPY 2 threshold), local CRC brings the mean FNR to 0.06–0.07 at m = 20 (23–29% of pCR cleared) and 0.08–0.09 at m = 30 (32–40% cleared); 37–48% are cleared at m = 75. Below m ≈ 13 (fewer than 9 residual-disease cases at 73% prevalence) the method can clear almost nobody, as the theory says.
3. **Pooling with I-SPY 2 does not repair a broken model.** The 173 I-SPY 2 calibration patients dominate: ANCHOR-tab's FNR only falls from 0.22 to 0.16 at m = 75.
4. **A fixed 50/50 mixture looks safe at small m but drifts back.** The balanced weighted CRC meets the bar at m = 10 (FNR ≈ 0.10, 34–38% cleared) only because its test-point correction is large when m is small; as m grows the broken I-SPY 2 half keeps half of the weight and the FNR rises to 0.13–0.14. A mixture weight that shifts toward local data as m grows would be the fix (not run).
5. **Label-free covariate-shift weighting is safe but conservative.** A domain classifier separates the cohorts almost perfectly (AUROC 0.98, with or without the BPE features), so weighted CRC keeps FNR ≈ 0–0.02 for every model, including the broken ones, but clears only 13–23% of pCR patients. It is a reasonable "day 0" fallback before any local labels exist.
6. **Per-subtype (Mondrian) thresholds stay unsafe** at every m (FNR 0.15–0.36), consistent with Tier 4: the HER2+ strata are too small.
7. **High-probability (NP, δ = 0.10) local thresholds** need ≥ 22 local residual cases before clearing anyone and clear at most 22% by m = 75: the price of a per-deployment guarantee.
8. **Volume alone (B1) cannot be usefully recertified:** local CRC on B1 clears ≤ 2% of pCR patients at every m (its one-feature scores separate the low-risk tail poorly on I-SPY 1).
9. At α = 5% almost nothing is both safe and useful with ≤ 75 local patients; only ANCHOR-tab-core with the balanced mixture at m = 30 meets the bar.

## Recommendation for a new site (e.g. MNJ)

- Day 0: deploy with the label-free weighted threshold (safe, low yield) or the source threshold if the model passed a transportability check (A6).
- After ~30 labelled local patients (about 22 with residual disease): switch to a local CRC threshold; re-fit as more cases arrive.
- Prefer models without site-specific features (BPE): they transferred without any recertification.

Caveat: I-SPY 1 labels were unlocked in Tier 4, so this is a transfer analysis on a cohort already seen once; the same simulation should be repeated on QIN-Breast / NACT-Pilot as unseen targets.
