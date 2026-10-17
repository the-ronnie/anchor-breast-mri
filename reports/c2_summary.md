# C2 summary: is the 5 mm tumour-bed margin a tuning choice that matters? (17 Oct 2026)

Scripts: `scripts/c2_margin_features.py` (Ada CPU, < 2 min: bed features for margins 0 / 3 / 5 / 10 mm from the frozen 1 mm crops via exact distance transforms) and `scripts/c2_margin_eval.py` (laptop). Full table: [c2_margin.md](c2_margin.md).

**Setup.** The 7 bed features of ANCHOR-tab-core (residual FTV in the bed, its fraction of T0 FTV, PE mean / p95, SER mean, washout fraction, share of T3 FTV inside the bed) are recomputed with the bed shrunk or grown; everything else is unchanged; the model is refit on I-SPY 2 train exactly as before and thresholded by CRC (α = 10%) on cal. Median bed volume: 7 / 18 / 26 / 58 mL for 0 / 3 / 5 / 10 mm.

## Findings

1. **The margin barely matters.** Across 0–10 mm: cal AUROC 0.756–0.775, certified yield on cal halves 31–38% of pCR patients at mean FNR 0.098–0.101; external I-SPY 1 FNR 0.110–0.134 (all CIs include 0.10) and NACT 0–2 / 41 missed. The N2 effect is not a tuning artefact.
2. **Tighter is marginally better as a single feature, wider is marginally worse as a model.** Residual-in-bed AUROC 0.735 (0 mm) → 0.717 (10 mm); the 10 mm model has the lowest cal AUROC (0.756) and yield (31%), as more healthy enhancing tissue enters the bed.
3. **The crop-based 5 mm features reproduce the frozen native-grid ones within noise** (cal AUROC 0.775 vs 0.774), which validates using the crops for further bed experiments.
4. Single test-split FNRs (0.061–0.104) move by one or two patients between margins; they are within sampling error of 115 residual cases.

Conclusion: keep the pre-specified 5 mm margin; report this table as a sensitivity analysis.
