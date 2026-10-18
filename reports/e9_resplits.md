# E9: tab-core vs v2-tab over 200 random re-splits of I-SPY 2

Pre-registration: [round4_preregistration.md](round4_preregistration.md). Frozen split sizes (517 / 173 / 175), stratified by subtype × outcome; both models refit per re-split; CRC α = 0.10 on cal. Percentiles describe split-to-split variation.

| Model | Mean test FNR | Share of re-splits with FNR > 0.10 | Mean % pCR cleared (2.5–97.5 pct) |
|---|---|---|---|
| tab-core (15) | 0.095 | 42% | 37.2% (23–52) |
| v2-tab (22, + trajectory) | 0.100 | 50% | 37.8% (25–53) |

**Paired difference v2-tab − tab-core in % pCR cleared:** mean +0.6 points (2.5–97.5 pct -15.0 to +15.0); v2-tab clears more in 52% of re-splits, the same in 8%, fewer in 40%. Paired difference in FNR: mean +0.005.

Per subtype (pooled over re-splits):

| Subtype | tab-core FNR | v2-tab FNR | tab-core % pCR cleared | v2-tab % pCR cleared |
|---|---|---|---|---|
| HR+/HER2- | 0.008 | 0.019 | 8% | 13% |
| HR+/HER2+ | 0.129 | 0.186 | 25% | 32% |
| HR-/HER2+ | 0.402 | 0.306 | 82% | 77% |
| TN | 0.174 | 0.155 | 39% | 37% |
