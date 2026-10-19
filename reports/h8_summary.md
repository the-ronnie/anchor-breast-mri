# H8 summary: why women aged ≥ 60 are protected less well, and a label-free fix (19 Oct 2026)

Pre-registration: [round5_preregistration.md](round5_preregistration.md) (H8 section, pushed before the run). Script: `scripts/h8_age.py` (laptop, about 1 min). Full output: [h8_age.md](h8_age.md). The data are all 865 I-SPY 2 patients, scored with the frozen models (train out-of-fold, cal, test).

## Part A: what is different about older women (descriptive)
| | ≥ 60 | < 60 | p |
|---|---|---|---|
| Residual cancers: T0 tumour volume (mL) | 10.6 | 16.8 | 0.001 |
| Residual cancers: T3 tumour volume (mL) | 0.66 | 0.99 | 0.017 |
| Residual cancers: residue inside the tumour bed (mL) | 0.25 | 0.52 | 0.008 |
| Residual cancers: ANCHOR score | 0.76 | 0.79 | 0.07 |
| pCR patients: ANCHOR score | 0.45 | 0.56 | 0.005 |
| pCR patients: background enhancement (BPE proxy, T3) | 25 | 33 | 0.009 |

Treatment classes are distributed alike in both age groups.

**Reading.**
- Older women's tumours are smaller to begin with and leave less visible residue.
- Their breast tissue enhances less (the known post-menopausal fall in background enhancement).
- So ANCHOR scores older women lower overall:
  - it clears more of them correctly (H2: 53% of pCR cleared vs 30–40%);
  - small residual cancers in this group fall below the threshold more often (H2: FNR 0.16).
- This is an *age-dependent score shift*, not a subtype effect.

## Part B: age-mix-weighted certification (pre-registered)
Calibration pool: I-SPY 2 cal + train OOF; 500 halves. Cells: mean target FNR / % pCR cleared.

| Target population | Pooled CRC | Age-mix weighted | Age × subtype weighted |
|---|---|---|---|
| I-SPY 2 age mix | 0.098 / 34% | 0.097 / 34% | 0.095 / 34% |
| twice as many women ≥ 60 | **0.104** / 37% | 0.095 / 35% | 0.094 / 35% |
| three times as many | **0.108** / 39% | 0.093 / 36% | 0.091 / 36% |
| half as many (younger) | 0.094 / 32% | 0.096 / 33% | 0.095 / 33% |

**The criterion is met.** The pooled threshold drifts above α in older populations. Weighting by the hospital's age mix, which needs no outcomes, keeps the miss rate at or below 0.10, costing nothing at the I-SPY 2 mix and 2–3 points in older mixes. Combining age and subtype is slightly more conservative.

## Conclusions
1. **The weak spot has a plausible mechanism:** smaller residual tumours and lower background enhancement in older women.
2. **The S2 recipe extends to age.** A new hospital can weight its calibration by its patients' age and subtype mix, both known before treatment, and keep the guarantee without outcome data. This adds a step to the MNJ protocol (H7).
3. **Mix weighting only fixes the *share* of older women, not the weakness within them.**
   - The FNR *within* women ≥ 60 stays higher. A per-age threshold would need many more older residual cases than the 91 in I-SPY 2 (F1: about 62 for an upper bound of 0.20 *per group* at each site).
   - For an older population, the honest options are recertifying locally (A1) or deferring borderline older patients to biopsy.
4. **I-SPY 1** (median age 48, max 69) has too few older women to check.
