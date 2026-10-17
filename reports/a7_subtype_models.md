# A7: subtype-aware models (one pooled CRC threshold, α = 0.10)

Re-split cells: mean FNR / mean % of pCR cleared over 200 random halves of cal + test. One-shot cells: missed / residual; % pCR cleared.

| Model | Cal AUROC | Re-splits: All | TN | HER2+ | HR+/HER2- | Test: All | I-SPY 1: All | I-SPY 1: TN + HER2+ | NACT missed |
|---|---|---|---|---|---|---|---|---|---|
| pooled | 0.774 | 0.094 / 43% | 0.177 / 41% | 0.164 / 64% | 0.013 / 11% | 7/115; 38% | 10/82; 70% | 9/34 | 0/41 |
| interactions | 0.784 | 0.097 / 45% | 0.192 / 47% | 0.171 / 65% | 0.006 / 9% | 8/115; 35% | 12/82; 70% | 11/34 | 0/41 |
| separate | 0.768 | 0.097 / 37% | 0.152 / 39% | 0.119 / 46% | 0.053 / 16% | 6/115; 27% | 14/82; 60% | 10/34 | 0/41 |
