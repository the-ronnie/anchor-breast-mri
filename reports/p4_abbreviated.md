# P4: abbreviated-protocol ANCHOR (no late post-contrast phase)

Late-phase inputs removed: bed_T3_ser_mean, bed_T3_washout. Thresholds: CRC α = 0.10 on I-SPY 2 cal. No test data. NACT-Pilot: 46 labelled patients with ≥ 3 DCE phases; v2 models there have no T1 / T2 features (training-median imputed).

Refit check: tab-core reproduces the frozen ANCHOR-tab-core cal scores to 3.3e-16.

| Model | Cal AUROC | Cal halves: FNR / % pCR cleared | I-SPY 1 AUROC | I-SPY 1 missed / residual (FNR, 95% CI) | I-SPY 1 % pCR cleared | NACT AUROC | NACT missed / residual | NACT % pCR cleared |
|---|---|---|---|---|---|---|---|---|
| tab-core (15, frozen inputs) | 0.774 | 0.098 / 34% | 0.835 | 10/82 = 0.122 (0.060–0.213) | 70% (21/30) | 0.980 | 0/41 = 0.000 (0.000–0.086) | 60% (3/5) |
| tab-core-AP (13, no late phase) | 0.775 | 0.097 / 34% | 0.834 | 10/82 = 0.122 (0.060–0.213) | 63% (19/30) | 0.980 | 0/41 = 0.000 (0.000–0.086) | 60% (3/5) |
| v2-tab (22) | 0.793 | 0.100 / 36% | 0.843 | 11/82 = 0.134 (0.069–0.227) | 67% (20/30) | 0.927 | 1/41 = 0.024 (0.001–0.129) | 40% (2/5) |
| v2-AP (20, no late phase) | 0.795 | 0.099 / 36% | 0.843 | 10/82 = 0.122 (0.060–0.213) | 60% (18/30) | 0.927 | 1/41 = 0.024 (0.001–0.129) | 40% (2/5) |
