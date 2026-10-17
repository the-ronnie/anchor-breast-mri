# C7 summary: how many training patients does the certified rule-out need? (17 Oct 2026)

Script: `scripts/c7_learning_curve.py` (laptop, ~3 min). Table: [c7_learning_curve.md](c7_learning_curve.md); figure: ![C7](fig_c7_learning_curve.png)

Stratified subsamples of I-SPY 2 train (50–517 patients, 20 repeats each) were used to fit the ANCHOR-tab-core recipe; calibration was fixed (full cal split, CRC α = 10%); evaluation on the I-SPY 2 test split and on I-SPY 1.

| Training patients | Test AUROC | Test FNR | Test % pCR cleared | I-SPY 1 FNR mean (SD) | I-SPY 1 % pCR cleared |
|---|---|---|---|---|---|
| 50 | 0.80 | 0.074 | 37% | 0.19 (0.12) | 57% |
| 200 | 0.83 | 0.072 | 40% | 0.18 (0.10) | 67% |
| 400 | 0.84 | 0.065 | 36% | 0.17 (0.04) | 68% |
| 517 (all) | 0.84 | 0.052 | 35% | 0.12 | 70% |

## Findings
1. **Inside the development cohort, the guarantee and the yield need little training data.** With only 50 training patients the test FNR is already ≤ α (calibration absorbs a weaker model) and the certified yield (35–40% of pCR) is flat across sizes; AUROC saturates near 0.83 by ≈ 200 patients.
2. **Transfer to a new cohort needs more.** On I-SPY 1 the realised FNR falls from 0.19 (SD 0.12 across subsamples) at 50 patients to 0.17 (SD 0.04) at 400 and 0.12 with all 517: small training sets produce models whose guarantee transfers erratically. A site that trains its own model on a few hundred patients should still recertify (A1) before deployment elsewhere.
3. B1 (FTV only) is identical at every size by construction (one feature: the ranking does not depend on the fit).
