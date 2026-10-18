# E9 summary: is the trajectory gain real? (18 Oct 2026)

Pre-registration: [round4_preregistration.md](round4_preregistration.md), pushed before the run. Script: `scripts/e9_resplits.py` (laptop, about 3 min). Full output: [e9_resplits.md](e9_resplits.md). Per-re-split results: `preds/e9_resplits.csv`.

**Design.**
- 200 random re-splits of all 865 I-SPY 2 patients at the frozen sizes, stratified by subtype × outcome.
- In each, tab-core (15 inputs) and v2-tab (+ 7 T1 / T2 trajectory features) are refit on train, thresholded with CRC α = 0.10 on cal, and evaluated on test.

## Results

| Model | Mean test FNR | Re-splits with FNR > 0.10 | Mean % pCR cleared (2.5–97.5 pct) |
|---|---|---|---|
| tab-core | 0.095 | 42% | 37.2% (23–52) |
| v2-tab | 0.100 | 50% | 37.8% (25–53) |

- **Paired difference v2-tab − tab-core:** +0.6 points of pCR cleared on average (2.5–97.5 pct −15 to +15).
- v2-tab clears more patients in 52% of re-splits, the same in 8%, and fewer in 40%.
- **The pre-registered criterion for a robust gain is not met** (mean > 0 *and* ≥ 80% of re-splits).

## Conclusions
1. **The trajectory features do not robustly raise the certified yield.** v2's +10 points on the frozen test split (42% vs 32%, F1: p = 0.21) and its +3 points in calibration halves were largely the luck of one split. Over 200 re-splits the gain averages +0.6 points.
2. **Split-to-split variation is large.** The yield of one model ranges from about 23% to 52% across re-splits. Any single-split comparison of certified yield in this project is a weak signal: Tier 2–4, the A/C experiments, v2 and B5 alike. This is the most important caution for the report.
3. **The guarantee itself is solid.** The mean realised FNR equals α (0.095 / 0.100), as CRC promises on average. In individual 175-patient test sets it exceeds 0.10 about half the time. That is expected for a marginal guarantee, and it is why the Clopper–Pearson intervals in the report matter.
4. **By subtype, v2 trades protection between groups rather than improving overall.** Its FNR is higher in HR+ subtypes (HR+/HER2+ 0.129 → 0.186) and lower in HER2-enriched (0.402 → 0.306) and TN (0.174 → 0.155).
5. **What survives from the four-visit work:**
   - the segmentation-shift curve (B3);
   - the trajectory phenotypes (B1);
   - the staged 12-week rule, which certifies some pCR patients earlier at the same miss rate (B4, held on I-SPY 2 test, I-SPY 1 and NACT);
   - automated volume change beats the radiologist's diameter change mid-treatment (R1).

   What does not survive is "trajectory features raise the final certified yield".
