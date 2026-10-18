# N10 summary: a deferral flag for new enhancement after a strong early response (18 Oct 2026)

Pre-registration: [round4_preregistration.md](round4_preregistration.md), pushed before the run. Script: `scripts/n10_new_enhancement.py`. Full output: [n10_new_enhancement.md](n10_new_enhancement.md).

**Idea (from X5).** The 3 I-SPY 1 TN residual cancers newly cleared by v2 had shrunk strongly by T1, and most of their T3 enhancement was new. The flag fixed in advance: early shrinkage ≥ 50% **and** ≥ 50% of T3 enhancement new since T2. Rule: defer flagged patients among those ANCHOR clears.

## Results (CRC α = 0.10)

| Cohort · score | Flagged | Residual rate among cleared: flagged vs not flagged | Deferring the flag removes residual / pCR |
|---|---|---|---|
| I-SPY 2 train + cal · frozen ANCHOR | 90 / 690 | 0.38 vs 0.36 | 15 / 25 |
| I-SPY 2 train + cal · v2 | 90 / 690 | 0.37 vs 0.32 | 18 / 31 |
| NACT-Pilot · both | 4 / 46 | (no flagged residual cancers among cleared) | 0 / ≤ 1 |
| I-SPY 1 (descriptive) · frozen / v2 | 13 / 112 | 0.17 / 0.22 vs 0.35 / 0.41 | 1 / 5, 2 / 7 |

## Conclusion
**Negative: the pre-registered usefulness criterion is not met.**
- Among cleared patients, flagged patients are no more likely to have residual cancer than unflagged ones (0.38 vs 0.36 on 690 I-SPY 2 patients).
- Deferring them costs more pCR patients than residual cancers it catches, which is about what random deferral would do.
- The pattern seen in 3 I-SPY 1 cases (X5) is not a general marker. "New enhancement at T3 after a strong early response" is common: 13% of patients are flagged, mostly people who respond completely.
- This closes the X5 lead. The remaining misses stay invisible to every signal tried: imaging, trajectory, CNN attention, registration QC, seed disagreement (C6), and now this flag.
