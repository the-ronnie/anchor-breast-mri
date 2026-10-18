# R1: ANCHOR vs the radiologist's MRI assessment (I-SPY 1)

111 labelled I-SPY 1 patients with a radiologist pre-surgery LD (82 residual, 29 pCR). rCR = radiologic complete response (pre-surgery LD = 0 mm). ANCHOR thresholds: CRC α = 0.10 on I-SPY 2 cal (frozen). Labels were unlocked in Tier 4; this is a descriptive comparison (logged).

## 1. Clearing rules

| Rule | Cleared | Missed / residual = FNR (95% CI) | pCR cleared | NPV | Misses with RCB II–III |
|---|---|---|---|---|---|
| Radiologist: rCR (LD = 0) | 19 | 6/82 = 0.073 (0.027–0.152) | 13/29 = 45% | 0.68 | 4 |
| ANCHOR (fused), certified | 25 | 8/82 = 0.098 (0.043–0.183) | 17/29 = 59% | 0.68 | 6 |
| ANCHOR v2, certified | 30 | 11/82 = 0.134 (0.069–0.227) | 19/29 = 66% | 0.63 | 9 |
| rCR and ANCHOR (fused) both clear | 11 | 2/82 = 0.024 (0.003–0.085) | 9/29 = 31% | 0.82 | 1 |
| rCR or ANCHOR (fused) clears | 33 | 12/82 = 0.146 (0.078–0.242) | 21/29 = 72% | 0.64 | 9 |

## 2. ANCHOR at the radiologist's yield

Threshold chosen on I-SPY 1 outcomes so that ANCHOR (fused) clears the same number of pCR patients as rCR (13) (λ = 0.439; certified λ = 0.476). Descriptive only.

| Rule | Cleared | Missed / residual = FNR (95% CI) | pCR cleared | NPV | Misses with RCB II–III |
|---|---|---|---|---|---|
| Radiologist: rCR | 19 | 6/82 = 0.073 (0.027–0.152) | 13/29 = 45% | 0.68 | 4 |
| ANCHOR (fused), yield-matched | 19 | 6/82 = 0.073 (0.027–0.152) | 13/29 = 45% | 0.68 | 5 |

Residual-disease patients cleared by rCR only: 4; by ANCHOR yield-matched only: 4; exact McNemar p = 1.000.

Residual-disease patients cleared by rCR only: 4; by ANCHOR certified only: 6; exact McNemar p = 0.754.

Overlap of the two clearing rules (all patients):

| | ANCHOR does not clear | ANCHOR clears |
|---|---|---|
| rCR no | 78 | 14 |
| rCR yes | 8 | 11 |

## 3. Discrimination (residual disease vs pCR)

| Score | n | AUROC (95% CI) | DeLong p vs ANCHOR (fused) |
|---|---|---|---|
| ANCHOR (fused) | 111 | 0.842 (0.76–0.92) |  |
| ANCHOR v2 | 111 | 0.839 (0.75–0.92) | 0.886 |
| Radiologist pre-surgery LD | 111 | 0.730 (0.61–0.85) | 0.083 |
| Radiologist LD change T0→T3 (%) | 111 | 0.736 (0.62–0.86) | 0.107 |
| Automated pre-surgery LD (largest FTV component) | 111 | 0.698 (0.59–0.80) | 0.005 |
| Automated pre-surgery FTV | 111 | 0.718 (0.62–0.81) | 0.008 |

## 4. Mid-treatment response: radiologist vs automated

| Visit | Radiologist LD change AUROC (n) | Automated LD change AUROC | Automated FTV change AUROC |
|---|---|---|---|
| T1 | 0.631 (111) | 0.693 (105) | 0.703 (105) |
| T2 | 0.640 (111) | 0.735 (106) | 0.757 (106) |

## 5. Automated vs radiologist LD

| Visit | n | Spearman ρ | Median radiologist LD (mm) | Median automated LD (mm) |
|---|---|---|---|---|
| T0 | 111 | 0.68 | 65 | 53 |
| T1 | 105 | 0.48 | 57 | 46 |
| T2 | 106 | 0.53 | 42 | 19 |
| T3 | 111 | 0.46 | 22 | 10 |

## 6. Residual-disease patients cleared by either rule

| Patient | Subtype | RCB | rCR | ANCHOR clears | Radiologist LD T0 → T3 (mm) | Automated FTV T3 (mL) |
|---|---|---|---|---|---|---|
| ISPY1_1034 | TN | 3 | yes | yes | 88 → 0 | 0.00 |
| ISPY1_1083 | HR+/HER2+ | 2 | yes |  | 90 → 0 | 0.02 |
| ISPY1_1096 | HR-/HER2+ | 2 |  | yes | 44 → 1 | 0.00 |
| ISPY1_1122 | HR-/HER2+ | 2 |  | yes | 65 → 25 | 0.00 |
| ISPY1_1128 | HR+/HER2+ | 1 |  | yes | 23 → 12 | 0.00 |
| ISPY1_1147 | TN | 2 |  | yes | 63 → 9 | 0.08 |
| ISPY1_1161 | HR-/HER2+ | 1 | yes | yes | 81 → 0 | 0.01 |
| ISPY1_1164 | HR+/HER2- | 2 |  | yes | 35 → 10 | 0.05 |
| ISPY1_1166 | HR+/HER2- | 2 | yes |  | 58 → 0 | 0.13 |
| ISPY1_1168 | TN | 2 |  | yes | 36 → 39 | 0.00 |
| ISPY1_1217 | HR+/HER2- |  | yes |  | 25 → 0 | 0.00 |
| ISPY1_1218 | TN | 2 | yes |  | 113 → 0 | 0.00 |
