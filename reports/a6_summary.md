# A6 summary: can a label-free screen catch non-transportable features? (16 Oct 2026)

Script: `scripts/a6_transportability.py` (~10 s). Full tables: [a6_transportability.md](a6_transportability.md).

**Question.** In Tier 4, models using the BPE proxy and the bed enhancement fraction broke the miss-rate guarantee on I-SPY 1 (FNR 0.22–0.23); the pre-specified ANCHOR-tab-core, which dropped those three features by reasoning about their mask definitions, held (0.122). Would an automatic, label-free check on unlabelled target scans have found the same features?

**Screen.** For each of the 18 ANCHOR-tab features: standardised mean difference and a univariate domain AUROC between I-SPY 2 (865) and I-SPY 1 (121), no labels. Flag if |SMD| > 0.5 or AUROC > 0.70; refit without flagged features; CRC threshold on I-SPY 2 cal; one evaluation on I-SPY 1. The refits reproduce the frozen models exactly (max |diff| 6e-16).

## Findings

1. **The marginal screen misses the main culprits.** The BPE means look the same in both cohorts (domain AUROC 0.56–0.62, |SMD| ≤ 0.33) and are not flagged. Of the three hand-excluded features, only the bed enhancement fraction is flagged (AUROC 0.81).
2. **It flags features whose *definition* differs between sites instead.** T3 longest diameter (median 68 vs 28 mm), T3 sphericity, bed SER and washout, and the share of T3 FTV inside the bed (0.50 vs 0.97) all differ sharply. These reflect I-SPY 1's site-specific FTV thresholds, 3–6-phase DCE (later "late" phase) and tighter VOIs, not biology.
3. **Dropping what it flags keeps the guarantee, but costs yield.** The automatic screen (9 features dropped) gives I-SPY 1 FNR 0.122 (0.060–0.213), the same as the hand-picked model, but clears 43% of pCR patients instead of 70%. A gentler cutoff (AUROC > 0.80, 2 features dropped) also holds the guarantee (FNR 0.134) and clears 60%.
4. **What broke the guarantee (post hoc, uses labels).** Removing the bed enhancement fraction alone gives the biggest drop (FNR 0.22 → 0.146); removing both BPE means gives 0.171; only removing all three gives 0.122. So both the bed enhancement fraction and BPE carried the failure; neither alone explains it.
5. **Lesson.** Breakage came from features whose *meaning* changes with the site's breast-tissue mask (relationship to outcome shifts), which a marginal-distribution screen cannot see. A screen like this is a useful conservative safeguard (it would have kept the guarantee) but the hand-reasoned "does this feature depend on a site-specific mask or protocol?" check gave a better model. Best practice: do both, then re-certify locally (A1).
