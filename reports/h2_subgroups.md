# H2: does the guarantee hold across treatment arms and patient groups?

Pre-registration: [round5_preregistration.md](round5_preregistration.md). Tab-core T3 rule, CRC α = 0.10 on cal, 200 E9 re-splits of all 865 I-SPY 2 patients. Per group: mean realised FNR on test (over re-splits where the group has residual cases in test), share of re-splits with FNR > 0.15, mean % pCR cleared. Cohort counts are over all 865.

| Factor | Group | Patients (residual) | Mean FNR (2.5–97.5 pct) | Re-splits FNR > 0.15 | Mean % pCR cleared |
|---|---|---|---|---|---|
| Treatment class | Chemotherapy only | 156 (127) | 0.078 (0.00–0.19) | 8% | 23% |
| Treatment class | HER2-targeted | 257 (142) | 0.156 (0.03–0.31) ⚠ | 54% | 51% |
| Treatment class | Immunotherapy | 64 (33) | 0.051 (0.00–0.29) | 16% | 20% |
| Treatment class | Other targeted | 326 (233) | 0.075 (0.02–0.16) | 4% | 32% |
| Treatment class | PARP + platinum | 62 (36) | 0.081 (0.00–0.25) | 22% | 30% |
| Race | Asian | 57 (37) | 0.174 (0.00–0.50) ⚠ | 55% | 39% |
| Race | Black | 97 (66) | 0.068 (0.00–0.22) | 10% | 28% |
| Race | Other / unknown | 18 (11) | 0.078 (0.00–0.69) (small) | 17% | 62% |
| Race | White | 693 (457) | 0.094 (0.03–0.16) | 6% | 38% |
| Age | 40–49 | 265 (170) | 0.097 (0.00–0.21) | 17% | 33% |
| Age | 50–59 | 282 (184) | 0.094 (0.00–0.19) | 18% | 40% |
| Age | < 40 | 184 (124) | 0.046 (0.00–0.14) | 2% | 30% |
| Age | nan | 3 (2) | 0.000 (0.00–0.00) (small) | 0% | 55% |
| Age | ≥ 60 | 131 (91) | 0.161 (0.00–0.32) ⚠ | 51% | 53% |
| Menopausal status | N/A | 145 (97) | 0.163 (0.04–0.35) ⚠ | 52% | 36% |
| Menopausal status | Peri | 31 (19) | 0.122 (0.00–0.50) (small) | 39% | 29% |
| Menopausal status | Post | 270 (174) | 0.089 (0.00–0.19) | 12% | 50% |
| Menopausal status | Pre | 419 (281) | 0.074 (0.02–0.16) | 4% | 30% |
| MammaPrint | High-1 | 453 (351) | 0.079 (0.01–0.16) | 4% | 32% |
| MammaPrint | High-2 | 412 (220) | 0.122 (0.04–0.23) | 26% | 40% |

## Leave one treatment class out

Tab-core fit and calibrated (3 : 1) on the other classes; evaluated once on the held-out class.

| Held-out class | Patients (residual) | Missed / residual = FNR (95% CI) | % pCR cleared |
|---|---|---|---|
| Chemotherapy only | 156 (127) | 12/127 = 0.094 (0.050–0.159) | 28% |
| HER2-targeted | 257 (142) | 19/142 = 0.134 (0.083–0.201) | 33% |
| Immunotherapy | 64 (33) | 0/33 = 0.000 (0.000–0.106) | 16% |
| Other targeted | 326 (233) | 17/233 = 0.073 (0.043–0.114) | 31% |
| PARP + platinum | 62 (36) | 2/36 = 0.056 (0.007–0.187) | 19% |
