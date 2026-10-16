# A5 summary: what ANCHOR means per 100 patients when combined with biopsy (16 Oct 2026)

Script: `scripts/a5_biopsy_pathway.py` (< 1 s). Full tables (incl. by subtype): [a5_biopsy_pathway.md](a5_biopsy_pathway.md).

**Pathway.** The MRI rule picks who is offered an image-guided biopsy instead of going straight to surgery; surgery is omitted only if the biopsy is also negative. Biopsy sensitivity is a plug-in from the surgery-omission trials (core 50% as in NRG-BR005, MICRA 63%, intelligent VAB 95%); specificity 100%; MRI and biopsy errors assumed independent (optimistic: residue invisible on MRI may also be harder to sample).

## Per 100 patients (ANCHOR fused, α = 10%, with registration-QC deferral)

| Cohort | Biopsy | Biopsies | Surgeries avoided | Cancers left in place | Pathway miss rate | Same biopsy for everyone: miss rate |
|---|---|---|---|---|---|---|
| I-SPY 2 test | core 50% | 13 | 9.7 | 1.4 | 2.2% | 50% |
| I-SPY 2 test | intelligent VAB 95% | 13 | 9.7 | 0.1 | 0.2% | 5% |
| I-SPY 1 external | core 50% | 21 | 15.2 | 2.7 | 3.7% | 50% |
| I-SPY 1 external | intelligent VAB 95% | 21 | 15.2 | 0.3 | 0.4% | 5% |

## Findings

1. **MRI triage turns a weak biopsy into an acceptable pathway.** On its own, a 50%-sensitive core biopsy would leave half of all residual cancers in place. Offering it only to ANCHOR-cleared patients brings the pathway miss rate to 2–4% while still sparing 28–57% of pCR patients from surgery.
2. **It saves biopsies.** 13–21 biopsies per 100 patients instead of 100, for 10–15 avoided surgeries per 100 (biopsy-everyone avoids 27–34, but with intelligent VAB still misses 5% of residual cancers vs 0.2–0.4%).
3. **The simple OPTIMIST-style imaging rule (residual ≤ 10 mm and SER ≤ 1.6) is not safe without an excellent biopsy.** It offers biopsy to 30–51 per 100 and spares more pCR patients (47–80%), but with core biopsy its pathway miss rate is 11–20%.
4. **Where it helps depends on subtype.** HR−/HER2+ patients are mostly offered biopsy (67–69 per 100, sparing 54–60 surgeries per 100); HR+/HER2− patients almost never (0–2 per 100), consistent with their low pCR rate.
5. **Main caveat.** The independence assumption is optimistic; the 6 / 14 wrongly cleared patients with no enhancing tissue at T3 (Tier 4) are exactly the ones a targeted biopsy may also miss. A conservative sensitivity analysis would halve the biopsy sensitivity among MRI-cleared residual cases.
