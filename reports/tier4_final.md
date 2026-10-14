# Tier 4 / final gate: subgroup audit, decision curves, failures, re-split variance (14 Oct 2026)

Frozen models (tag `tier3-freeze`). Thresholds: conformal risk control at α = 10% on the I-SPY 2 cal split.
I-SPY 2 test: 175 patients. I-SPY 1: 112 (pre-registered cohort with labels).

## Subgroup audit (T4.3)

![forest](fig_forest.png)

| Cohort | Model | Group | n (res / pCR) | AUROC (95% CI) | FNR (95% CI) | % pCR cleared |
|---|---|---|---|---|---|---|
| ispy2_test | ANCHOR (fused) | All | 175 (115 / 60) | 0.846 (0.785–0.899) | 0.052 (0.019–0.110) | 32% |
| ispy2_test | ANCHOR (fused) | HR+/HER2- | 68 (56 / 12) | 0.762 (0.611–0.887) | 0.000 (0.000–0.064) | 0% |
| ispy2_test | ANCHOR (fused) | HR+/HER2+ | 29 (18 / 11) | 0.919 (0.798–1.000) | 0.000 (0.000–0.185) | 18% |
| ispy2_test | ANCHOR (fused) | HR-/HER2+ | 15 (5 / 10) | 0.820 (0.420–1.000) | 0.200 (0.005–0.716) | 90% |
| ispy2_test | ANCHOR (fused) | TN | 63 (36 / 27) | 0.793 (0.669–0.896) | 0.139 (0.047–0.295) | 30% |
| ispy2_test | ANCHOR-tab-core | All | 175 (115 / 60) | 0.842 (0.779–0.898) | 0.061 (0.025–0.121) | 38% |
| ispy2_test | ANCHOR-tab-core | HR+/HER2- | 68 (56 / 12) | 0.768 (0.615–0.891) | 0.000 (0.000–0.064) | 8% |
| ispy2_test | ANCHOR-tab-core | HR+/HER2+ | 29 (18 / 11) | 0.955 (0.863–1.000) | 0.000 (0.000–0.185) | 18% |
| ispy2_test | ANCHOR-tab-core | HR-/HER2+ | 15 (5 / 10) | 0.800 (0.409–1.000) | 0.400 (0.053–0.853) | 90% |
| ispy2_test | ANCHOR-tab-core | TN | 63 (36 / 27) | 0.793 (0.666–0.898) | 0.139 (0.047–0.295) | 41% |
| ispy2_test | B2 published-style | All | 175 (115 / 60) | 0.784 (0.716–0.851) | 0.104 (0.055–0.175) | 32% |
| ispy2_test | B2 published-style | HR+/HER2- | 68 (56 / 12) | 0.683 (0.534–0.812) | 0.000 (0.000–0.064) | 0% |
| ispy2_test | B2 published-style | HR+/HER2+ | 29 (18 / 11) | 0.788 (0.601–0.933) | 0.111 (0.014–0.347) | 9% |
| ispy2_test | B2 published-style | HR-/HER2+ | 15 (5 / 10) | 0.840 (0.556–1.000) | 0.400 (0.053–0.853) | 90% |
| ispy2_test | B2 published-style | TN | 63 (36 / 27) | 0.683 (0.556–0.801) | 0.222 (0.101–0.392) | 33% |
| ispy2_test | B1 FTV | All | 175 (115 / 60) | 0.717 (0.634–0.788) | 0.122 (0.068–0.196) | 32% |
| ispy2_test | B1 FTV | HR+/HER2- | 68 (56 / 12) | 0.732 (0.578–0.858) | 0.143 (0.064–0.262) | 33% |
| ispy2_test | B1 FTV | HR+/HER2+ | 29 (18 / 11) | 0.788 (0.605–0.939) | 0.111 (0.014–0.347) | 27% |
| ispy2_test | B1 FTV | HR-/HER2+ | 15 (5 / 10) | 0.860 (0.554–1.000) | 0.000 (0.000–0.522) | 30% |
| ispy2_test | B1 FTV | TN | 63 (36 / 27) | 0.699 (0.564–0.816) | 0.111 (0.031–0.261) | 33% |
| ispy1 | ANCHOR (fused) | All | 112 (82 / 30) | 0.847 (0.766–0.916) | 0.098 (0.043–0.183) | 60% |
| ispy1 | ANCHOR (fused) | HR+/HER2- | 54 (48 / 6) | 0.764 (0.615–0.906) | 0.021 (0.001–0.111) | 17% |
| ispy1 | ANCHOR (fused) | HR+/HER2+ | 14 (9 / 5) | 0.889 (0.646–1.000) | 0.111 (0.003–0.482) | 40% |
| ispy1 | ANCHOR (fused) | HR-/HER2+ | 13 (6 / 7) | 0.667 (0.286–1.000) | 0.500 (0.118–0.882) | 100% |
| ispy1 | ANCHOR (fused) | TN | 31 (19 / 12) | 0.825 (0.659–0.971) | 0.158 (0.034–0.396) | 67% |
| ispy1 | ANCHOR-tab-core | All | 112 (82 / 30) | 0.835 (0.744–0.910) | 0.122 (0.060–0.213) | 70% |
| ispy1 | ANCHOR-tab-core | HR+/HER2- | 54 (48 / 6) | 0.743 (0.595–0.894) | 0.021 (0.001–0.111) | 17% |
| ispy1 | ANCHOR-tab-core | HR+/HER2+ | 14 (9 / 5) | 0.800 (0.469–1.000) | 0.111 (0.003–0.482) | 60% |
| ispy1 | ANCHOR-tab-core | HR-/HER2+ | 13 (6 / 7) | 0.667 (0.286–1.000) | 0.500 (0.118–0.882) | 100% |
| ispy1 | ANCHOR-tab-core | TN | 31 (19 / 12) | 0.816 (0.652–0.958) | 0.263 (0.091–0.512) | 83% |
| ispy1 | B2 published-style | All | 112 (82 / 30) | 0.792 (0.699–0.874) | 0.232 (0.146–0.338) | 63% |
| ispy1 | B2 published-style | HR+/HER2- | 54 (48 / 6) | 0.806 (0.519–1.000) | 0.000 (0.000–0.074) | 0% |
| ispy1 | B2 published-style | HR+/HER2+ | 14 (9 / 5) | 0.311 (0.042–0.625) | 0.556 (0.212–0.863) | 40% |
| ispy1 | B2 published-style | HR-/HER2+ | 13 (6 / 7) | 0.667 (0.286–1.000) | 1.000 (0.541–1.000) | 100% |
| ispy1 | B2 published-style | TN | 31 (19 / 12) | 0.776 (0.600–0.933) | 0.421 (0.203–0.665) | 83% |
| ispy1 | B1 FTV | All | 112 (82 / 30) | 0.719 (0.620–0.808) | 0.341 (0.240–0.454) | 63% |
| ispy1 | B1 FTV | HR+/HER2- | 54 (48 / 6) | 0.760 (0.615–0.880) | 0.333 (0.204–0.484) | 67% |
| ispy1 | B1 FTV | HR+/HER2+ | 14 (9 / 5) | 0.511 (0.132–0.864) | 0.667 (0.299–0.925) | 40% |
| ispy1 | B1 FTV | HR-/HER2+ | 13 (6 / 7) | 0.595 (0.200–1.000) | 0.500 (0.118–0.882) | 71% |
| ispy1 | B1 FTV | TN | 31 (19 / 12) | 0.785 (0.614–0.943) | 0.158 (0.034–0.396) | 67% |

## Decision curves (T4.4)

![dca](fig_dca.png)

Net benefit of operating only when the predicted risk of residual disease is ≥ the threshold, vs operating on everyone. Full values: `tier4_dca.csv`.

Shaded 2–10% = pre-registered range. Almost no patient gets a predicted residual-disease risk below 10% (5th percentile ≈ 0.30), so in that range every model equals operate-on-all. Differences appear only at thresholds ≥ ~30% (post hoc).

| Cohort | Model | NB @ 2% | NB @ 5% | NB @ 10% | NB @ 30% | NB @ 50% |
|---|---|---|---|---|---|---|
| ispy1 | ANCHOR (fused) | 0.727 | 0.718 | 0.702 | 0.602 | 0.562 |
| ispy1 | ANCHOR-tab-core | 0.727 | 0.718 | 0.702 | 0.601 | 0.554 |
| ispy1 | B1 FTV | 0.727 | 0.718 | 0.702 | 0.617 | 0.464 |
| ispy1 | B2 published-style | 0.727 | 0.718 | 0.702 | 0.617 | 0.455 |
| ispy1 | Operate on all | 0.727 | 0.718 | 0.702 | 0.617 | 0.464 |
| ispy2_test | ANCHOR (fused) | 0.650 | 0.639 | 0.619 | 0.509 | 0.411 |
| ispy2_test | ANCHOR-tab-core | 0.650 | 0.639 | 0.619 | 0.511 | 0.417 |
| ispy2_test | B0 clinical | 0.650 | 0.639 | 0.619 | 0.505 | 0.371 |
| ispy2_test | B1 FTV | 0.650 | 0.639 | 0.619 | 0.510 | 0.314 |
| ispy2_test | B2 published-style | 0.650 | 0.639 | 0.619 | 0.515 | 0.354 |
| ispy2_test | Operate on all | 0.650 | 0.639 | 0.619 | 0.510 | 0.314 |

## Re-split variance (T2.3): I-SPY 2 cal + test pooled, 100 random 50/50 splits

| Model | Mean FNR | FNR 10th–90th pct | Splits with FNR > α | Mean % pCR cleared (10th–90th) |
|---|---|---|---|---|
| ANCHOR (fused) | 0.099 | 0.052–0.159 | 45% | 45% (32–59) |
| ANCHOR-tab-core | 0.098 | 0.055–0.151 | 40% | 45% (35–58) |
| B2 published-style | 0.096 | 0.045–0.155 | 40% | 30% (24–36) |
| B1 FTV | 0.092 | 0.052–0.144 | 41% | 27% (22–33) |
| B0 clinical | 0.100 | 0.057–0.148 | 48% | 34% (27–40) |

## Failure cases (T4.5): residual disease cleared by ANCHOR (fused) at α = 10% — 14 patients

Per-patient features in `tier4_failures.csv`; image overlays in `reports/failures/`.

| cohort     | subtype   |   n |
|:-----------|:----------|----:|
| ispy1      | HR+/HER2+ |   1 |
| ispy1      | HR+/HER2- |   1 |
| ispy1      | HR-/HER2+ |   3 |
| ispy1      | TN        |   3 |
| ispy2_test | HR-/HER2+ |   1 |
| ispy2_test | TN        |   5 |
