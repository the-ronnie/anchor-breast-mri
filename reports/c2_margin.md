# C2: tumour-bed margin sensitivity (ANCHOR-tab-core, α = 0.10)

Bed features recomputed from the frozen 1 mm crops for margins 0 / 3 / 5 / 10 mm (exact distance transforms of the 5 mm bed); all other inputs unchanged. 'frozen' = original native-grid features. Cal halves: 200 random halves.

Median bed volume (I-SPY 2, mL): 0 mm 7.3, 3 mm 17.8, 5 mm 26.2, 10 mm 58.3; median residual FTV in bed (mL): 0 mm 0.12, 3 mm 0.20, 5 mm 0.24, 10 mm 0.33.

| Bed features | bed residue AUROC (train+cal) | Train OOF AUROC | Cal AUROC | Cal halves FNR / % pCR | Test FNR / % pCR | I-SPY 1 FNR (95% CI) / % pCR | NACT missed / residual |
|---|---|---|---|---|---|---|---|
| frozen (5 mm, native grid) | 0.726 | 0.771 | 0.774 | 0.098 / 34% | 0.061 / 38% | 0.122 (0.06–0.21) / 70% | 0 / 41 |
| 0 mm (crop) | 0.735 | 0.784 | 0.769 | 0.098 / 35% | 0.078 / 45% | 0.122 (0.06–0.21) / 63% | 2 / 41 |
| 3 mm (crop) | 0.729 | 0.781 | 0.768 | 0.099 / 35% | 0.061 / 37% | 0.110 (0.05–0.20) / 63% | 0 / 41 |
| 5 mm (crop) | 0.724 | 0.773 | 0.775 | 0.101 / 38% | 0.104 / 43% | 0.122 (0.06–0.21) / 57% | 2 / 41 |
| 10 mm (crop) | 0.717 | 0.768 | 0.756 | 0.098 / 31% | 0.070 / 35% | 0.134 (0.07–0.23) / 70% | 1 / 41 |
