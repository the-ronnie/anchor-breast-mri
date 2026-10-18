# X5 (deep): where does the frozen Siamese look?

I-SPY 2 cal (n = 173) and I-SPY 1 (n = 112 labelled); 5 seeds averaged. Sanity check: probabilities here (no flip TTA) vs preds/anchor.csv on cal: r = 0.994. Occlusion sets the image channels inside the region to the patient's pre-contrast mean (0 after z-scoring).

| Cohort | Group | n | Bed share of volume | Grad-CAM share in bed (T3 / T0) | Enrichment T3 / T0 | Δp, bed blanked | Δp, control blanked |
|---|---|---|---|---|---|---|---|
| I-SPY 2 cal | pCR cleared | 19 | 1.8% | 4.9% / 4.0% | 2.5× / 2.3× | +0.077 | +0.001 |
| I-SPY 2 cal | residual missed | 10 | 2.3% | 6.2% / 5.6% | 2.6× / 2.3× | +0.111 | +0.001 |
| I-SPY 2 cal | residual flagged | 104 | 3.5% | 6.0% / 7.2% | 1.7× / 1.9× | +0.003 | +0.001 |
| I-SPY 2 cal | pCR flagged | 40 | 3.1% | 6.1% / 4.7% | 1.5× / 1.3× | +0.082 | +0.001 |
| I-SPY 1 | pCR cleared | 18 | 4.2% | 9.2% / 8.9% | 1.8× / 2.0× | +0.157 | -0.002 |
| I-SPY 1 | residual missed | 8 | 3.1% | 6.2% / 2.7% | 2.3× / 1.1× | +0.182 | -0.001 |
| I-SPY 1 | residual flagged | 74 | 3.4% | 5.2% / 7.7% | 1.5× / 1.7× | +0.005 | -0.001 |
| I-SPY 1 | pCR flagged | 12 | 3.8% | 6.0% / 8.3% | 1.4× / 1.6× | +0.092 | -0.000 |

**I-SPY 2 cal:** median Grad-CAM enrichment in the bed 1.7× (T3), 1.8× (T0); blanking the bed changes the probability by +0.057 vs +0.001 for a same-size control region (Wilcoxon p = 7.3e-03); residual +0.023, pCR +0.080.

**I-SPY 1:** median Grad-CAM enrichment in the bed 1.5× (T3), 1.7× (T0); blanking the bed changes the probability by +0.082 vs -0.001 for a same-size control region (Wilcoxon p = 1.4e-02); residual +0.022, pCR +0.135.
