# Y5: sensitivity and specificity of the rule-out (post hoc, descriptive)

Positive class = residual disease. **Sensitivity** = share of residual cancers *not* cleared (1 − miss rate). **Specificity** = share of pCR patients cleared (the 'yield'). **NPV** = share of cleared patients who truly have pCR; **PPV** = share of not-cleared patients with residual disease. Exact (Clopper-Pearson) 95% CIs. Frozen ANCHOR, λ = 0.4764 (CRC α = 0.10 on I-SPY 2 cal); the Youden row uses a cut-off chosen on train out-of-fold scores.

| Cohort | Residual / pCR | Sensitivity (95% CI) | Specificity (95% CI) | NPV (95% CI) | PPV | TP / FN / TN / FP |
|---|---|---|---|---|---|---|
| I-SPY 2 cal (threshold set here) | 114 / 59 | 91.2% (84.5–95.7) | 32.2% (20.6–45.6) | 0.66 (0.46–0.82) | 0.72 | 104 / 10 / 19 / 40 |
| I-SPY 2 held-out test | 115 / 60 | 94.8% (89.0–98.1) | 31.7% (20.3–45.0) | 0.76 (0.55–0.91) | 0.73 | 109 / 6 / 19 / 41 |
| I-SPY 1 (external) | 82 / 30 | 90.2% (81.7–95.7) | 60.0% (40.6–77.3) | 0.69 (0.48–0.86) | 0.86 | 74 / 8 / 18 / 12 |
| NACT-Pilot (external) | 41 / 5 | 100.0% (91.4–100.0) | 20.0% (0.5–71.6) | 1.00 (0.03–1.00) | 0.91 | 41 / 0 / 1 / 4 |
| I-SPY 2 held-out test, Youden cut-off (0.71) | 115 / 60 | 71.3% (62.1–79.4) | 81.7% (69.6–90.5) | 0.60 (0.48–0.70) | 0.88 | 82 / 33 / 49 / 11 |

Reading: the rule is built for high sensitivity (a miss rate near 10%) and pays with low specificity (about a third of pCR patients cleared on I-SPY 2, 60% on I-SPY 1). NACT-Pilot has only 5 pCR patients, so its specificity is not interpretable. The Youden row shows the usual trade-off: higher specificity, but a sensitivity far below the 90% target.
