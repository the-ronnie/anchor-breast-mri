# Tier 2 gate (13 Oct 2026)

Calibration-split analysis (200 random half-splits of cal; thresholds on one half, evaluated on the other): [tier2_rule_out.md](tier2_rule_out.md).

At α = 10% (conformal risk control, cal half-splits):

| Model | Mean FNR | % of all cleared | % of pCR cleared |
|---|---|---|---|
| B0 clinical | 0.093 | 17.1 | 32.3 |
| B1 FTV + change | 0.090 | 13.2 | 21.2 |
| B2 multi-feature + subtype | 0.092 | 15.9 | 28.7 |
| B3 radiomics | 0.096 | 17.0 | 31.4 |
| B4 nnU-Net volumes | 0.100 | 15.1 | 25.2 |
| **ANCHOR-tab (B2 + tumour-bed features)** | 0.099 | **18.8** | **36.1** |

Mondrian (per-subtype) thresholds run slightly above α (0.10–0.14 mean FNR) because subtype strata in cal are small (15–27 positives in HER2+ strata). Neyman–Pearson (δ = 0.10) keeps FNR ≈ 0.05 at roughly two-thirds of the yield.

**Gate model** chosen on cal before looking at test: ANCHOR-tab (highest cal yield). Test split scored once (`evaluate_test.py --gate tier2`, logged).

| Test (n = 175; 115 residual, 60 pCR) | Value |
|---|---|
| AUROC (95% CI) | **0.843 (0.778–0.899)** |
| α = 10%, CRC: cleared / FNR (95% CI) | 30 patients; **FNR 0.070 (0.031–0.132)**; 36.7% of pCR cleared; NPV 0.73 |
| α = 5%, CRC | 24 patients; FNR 0.052 (0.019–0.110); 30.0% of pCR cleared |
| α = 10%, NP (δ = 0.05) | 25 patients; FNR 0.052; 31.7% of pCR cleared |

**Gate: PASSED** (certified FNR ≤ 10% holds on the test split with yield > 0).

Caveat: NPV 0.73 means about a quarter of cleared patients still have residual disease (in breast or nodes; not yet broken down); this is why low-risk patients go to biopsy work-up, not straight to omission.
