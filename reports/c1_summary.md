# C1 summary: defer patients whose registration failed (16 Oct 2026)

Script: `scripts/c1_reg_deferral.py` (~1 s). Full tables: [c1_reg_deferral.md](c1_reg_deferral.md).

**Why.** 3 of the 14 residual-disease patients that ANCHOR wrongly cleared (Tier 4) had a failed T0 → T3 registration: the tumour bed was carried to the wrong place, so the bed features described healthy tissue. The registration QC value (Dice of the warped T0 reader VOI with the T3 reader VOI) is label-free, so a patient with a clearly failed registration can be sent to standard work-up ("defer") instead of being cleared.

**Rule.** Defer when warped-VOI Dice < τ. ANCHOR (fused), α = 10%, frozen threshold λ = 0.476. τ chosen on I-SPY 2 train + cal by net benefit (missed residual cases avoided minus pCR patients no longer cleared): **τ = 0.05**; τ = 0.10 ties on train + cal and is the more natural "clear failure" cut.

| Cohort | Without deferral: cleared / missed / FNR / NPV | τ = 0.05 | τ = 0.10 |
|---|---|---|---|
| I-SPY 2 test (175) | 25 / 6 / 0.052 / 0.76 | 2 deferred → 24 / 5 / 0.043 / 0.79 | 4 deferred → 22 / 5 / 0.043 / 0.77 |
| I-SPY 1 external (112) | 26 / 8 / 0.098 / 0.69 | 3 deferred → 24 / 7 / 0.085 / 0.71 | 4 deferred → 23 / 6 / 0.073 / 0.74 |

## Findings

1. **A one-line QC rule removes a quarter of the external misses.** On I-SPY 1, deferring the 4% of patients with warped-VOI Dice < 0.1 removes 2 of the 8 wrongly cleared residual cases (FNR 0.098 → 0.073, NPV 0.69 → 0.74) at the cost of one pCR patient (60% → 57% of pCR cleared).
2. **It costs almost nothing where registration works.** On I-SPY 2 only 1–2% of patients fall below 0.1; the test FNR drops 0.052 → 0.043 with 2–4 deferrals.
3. **Re-fitting the threshold after deferral changes nothing** (the deferred calibration patients all had scores above λ), so the frozen threshold can be kept.
4. Larger τ (0.4–0.5) defers 9–30% of patients for little extra safety; registration quality beyond "clearly failed" is not a useful deferral signal.
5. I-SPY 1 registration is worse (median warped-VOI Dice 0.60 vs 0.71), which is exactly where the rule helps: it is a cheap safeguard for new sites.

Suggested final rule for the report: **defer if warped-VOI Dice < 0.1, or if the 5-seed ensemble disagrees across the threshold (Tier 3)**; clear only otherwise.
