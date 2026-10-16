# A2 summary (tabular / fusion layer): does training for the decision raise the certified yield? (16 Oct 2026)

Script: `scripts/a2_decision_training.py` (~5 s). Full table: [a2_decision_training.md](a2_decision_training.md).

**Idea.** At a certified miss rate of α the threshold is set by the lowest-scoring residual-disease patients, and the yield is the share of pCR patients below it. Log-loss (used by every frozen model) does not focus on that region. Here a linear model on the same transportable inputs (ANCHOR-tab-core features + subtype, optionally + the Siamese deep logit) was trained with a **tail-focused pairwise loss** (partial AUC in the high-sensitivity region: rank the lowest-scoring q-fraction of residual-disease training patients above pCR patients), alone or blended with log-loss. Evaluation as for the frozen models: CRC at α = 10% on I-SPY 2 cal; 200 cal half-splits, I-SPY 2 test and I-SPY 1 one-shot.

## Findings

1. **The pure tail objective hurts.** Certified yield on cal halves drops from 34% to 15–22% of pCR patients (AUROC 0.78 → 0.64–0.74): with q × 342 ≈ 34–100 "tail" training patients the model overfits a handful of hard cases.
2. **A light blend helps a little internally but does not replicate.** Log-loss + 0.1–0.3 × tail term: cal halves 37–40% (vs 34%) at the same FNR, but I-SPY 2 test 38–45% (vs 43–47%) and I-SPY 1 50–63% (vs 57–73%). No robust gain.
3. **The guarantee is unaffected** (mean FNR 0.09–0.10 on cal halves for every variant), as expected: CRC works for any score.
4. **Interpretation.** With 517 training patients and ~15 inputs, log-loss is already close to the best linear ranking of the low-risk tail; the bottleneck is the information in the inputs (residue invisible on T3 DCE, A4 / C5), not the training objective. This lowers the expected value of the GPU version of A2 (conformal training of the Siamese network); it is kept as a low-priority item behind B1–B4.
