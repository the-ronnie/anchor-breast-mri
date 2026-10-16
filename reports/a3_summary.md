# A3 summary: can the miss-rate guarantee hold within each subtype? (16 Oct 2026)

Script: `scripts/a3_subgroup.py` (~3 s). Full tables: [a3_subgroup.md](a3_subgroup.md).

**Problem.** The frozen (pooled) threshold controls the miss rate on average, but errors concentrate where pCR is common: on 200 re-splits of I-SPY 2 cal + test, the realised FNR is 0.35 in HR−/HER2+ and 0.17 in TN (vs 0.02 in HR+/HER2−). Per-subtype (Mondrian) thresholds failed in Tier 4 because the cal strata are tiny. **Fix tried:** enlarge the calibration set with the 517 training patients' out-of-fold scores (456 residual cases in total; HR−/HER2+ still only 19).

## Findings

1. **With the enlarged set, per-subtype control works inside I-SPY 2.** Mondrian (cal + OOF): mean realised FNR HR+/HER2− 0.098, HR+/HER2+ 0.000, HR−/HER2+ 0.000, TN 0.056.
2. **It costs most of the yield.** Overall only 14% of pCR patients are cleared (vs 43% with the pooled threshold); TN 13% (vs 45%), HR−/HER2+ 3% (vs 90%). Making the guarantee hold in the high-pCR subtypes means clearing almost nobody in them — the same tension as A4.
3. **OOF scores are not quite exchangeable with the final model.** Pooling cal with OOF lowers the pooled FNR to 0.053 (conservative): OOF scores of residual-disease patients run slightly lower than the refit model's. That makes the augmented thresholds conservative, not unsafe.
4. **Per-subtype thresholds do not transfer.** On I-SPY 1 both Mondrian variants fail overall (FNR 0.17), now through HR+/HER2− (0.19–0.23), a subtype that was safe with the pooled threshold. The pooled threshold remains the most robust choice externally (0.10, and 0.07 with the OOF-augmented pooled threshold).

## Take-away

Subgroup-level guarantees are achievable only with more calibration data per subtype and at a large yield cost; with the data available, the pooled threshold plus **per-subtype reporting** (forest plot) is the honest choice, and a new site should re-certify locally (A1). The number of residual-disease HR−/HER2+ patients (19 in all of I-SPY 2 train + cal) is the binding limit.
