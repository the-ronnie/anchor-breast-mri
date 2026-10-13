# Tier 1 gate (13 Oct 2026)

Full cohort: 865 / 865 patients processed (feature v2). Split v1: 517 train / 173 cal / 175 test.
Test split scored once per model via `scripts/evaluate_test.py --gate tier1` (logged in `reports/test_access_log.csv`).
Full train / cal table: [tier1_baselines.md](tier1_baselines.md).

| Reference baseline | Train CV AUROC | Cal AUROC | **Test AUROC (95% CI)** | Published | Within ±0.05? |
|---|---|---|---|---|---|
| B1 FTV at T3 (logistic) | 0.682 | 0.662 | **0.717 (0.635–0.790)** | 0.70 (Hylton 2012, I-SPY 1) | Yes |
| B2 multi-feature + subtype | 0.737 | 0.734 | **0.784 (0.715–0.848)** | 0.81 (Li 2020, I-SPY 2) | Yes |

Pipeline check: our FTV matches the published UCSF FTV (Spearman 1.000 at T0, 0.997 at T3; median |diff| 0.000 cc, n = 380 overlap).

**Gate: PASSED** (B1 within ±0.05 of the published value; B2 runs end to end and is within 0.03 of the published model).

Rule-out on test (thresholds from cal, conformal risk control), for reference only:

| Model | α | Cleared (of 175) | % of pCR cleared | Observed FNR (95% CI) |
|---|---|---|---|---|
| B1 | 0.10 | 33 | 31.7% | 0.122 (0.068–0.196) |
| B2 | 0.10 | 31 | 31.7% | 0.104 (0.055–0.175) |
| B2 | 0.05 | 22 | 28.3% | 0.043 (0.014–0.099) |

The conformal guarantee is on average over calibration draws; single test-split FNRs of 0.10–0.12 at α = 0.10 are within sampling error (115 residual-disease patients).

Other full-cohort results (train / cal only):
- B3 radiomics (L1): CV 0.781, cal 0.730.
- ANCHOR-tab (B2 + tumour-bed features): CV 0.778, cal 0.774. Bed residual FTV alone 0.726 vs T3 FTV 0.684.
- B4 nnU-Net volumes: CV 0.700, cal 0.708. nnU-Net non-empty at T3 in 91% of pCR patients (n = 234).
