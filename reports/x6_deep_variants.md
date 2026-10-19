# X6 / P4: deep variants (no test data)

CRC α = 0.10 on I-SPY 2 cal; I-SPY 1 labels already unlocked (logged).

| Model | Cal AUROC | Cal halves: FNR / % pCR cleared | I-SPY 1 AUROC | I-SPY 1 missed / residual (95% CI) | I-SPY 1 % pCR cleared | NACT missed / residual |
|---|---|---|---|---|---|---|
| frozen Siamese (scratch) | 0.708 | 0.094 / 19% | 0.715 | 5/82 = 0.061 (0.02–0.14) | 13% | 2/41 |
| → fused with tab-core (stacker 0.87 / 0.27) | 0.786 | 0.097 / 33% | 0.847 | 8/82 = 0.098 (0.04–0.18) | 60% | 0/41 |
| MedicalNet-initialised Siamese | 0.709 | 0.093 / 10% | 0.727 | 4/82 = 0.049 (0.01–0.12) | 13% | 0/41 |
| → fused with tab-core (stacker 0.96 / 0.11) | 0.784 | 0.099 / 33% | 0.847 | 10/82 = 0.122 (0.06–0.21) | 63% | 0/41 |
| abbreviated-protocol Siamese (no late phase) | 0.658 | 0.094 / 12% | 0.698 | 1/82 = 0.012 (0.00–0.07) | 10% | 0/41 |
| → fused with tab-core-AP (stacker 0.90 / 0.16) | 0.781 | 0.097 / 34% | 0.839 | 8/82 = 0.098 (0.04–0.18) | 47% | 0/41 |
