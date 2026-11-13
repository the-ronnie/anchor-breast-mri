# Y1b: group guards vs simply tightening the threshold (fix for the Y1 gaps; post hoc, descriptive)

I-SPY 2 cal + test pooled (n = 347); 200 random 50/50 re-splits; thresholds fitted on one half, evaluated on the other (out of sample). A group needs 15 residual cases in the fitting half, otherwise it uses the pooled threshold; groups analysed have at least 25 residual cases overall. A **guard** uses the smaller of the pooled (α = 0.10) and the group threshold (CRC at the stated group α), so it only tightens where the pooled threshold is unsafe. **The fair comparison** is against pooled thresholds with a stricter α, which also raise every group's TPR but blindly: a strategy is worth having only if, at the same specificity, its worst group is better protected.

| Strategy | Overall TPR | Overall specificity | Worst group (TPR) | Subtype TPR gap (pts) |
|---|---|---|---|---|
| Pooled threshold, alpha = 0.10 (frozen rule) | 90.5% | 44.6% | 60+ (age_band): 80.5% | 15.5 |
| Pooled threshold, alpha = 0.08 | 92.6% | 35.2% | 60+ (age_band): 83.2% | 12.6 |
| Pooled threshold, alpha = 0.06 | 94.7% | 26.3% | TN (subtype): 89.4% | 10.4 |
| Pooled threshold, alpha = 0.05 | 95.6% | 22.6% | TN (subtype): 90.4% | 9.5 |
| Full Mondrian by subtype, alpha = 0.10 | 90.0% | 33.0% | 40-49 (age_band): 84.2% | 2.0 |
| Guard subtype + age, group alpha = 0.10 | 94.7% | 25.1% | Siemens (vendor): 89.7% | 6.5 |
| Guard subtype + age, group alpha = 0.15 | 92.6% | 34.9% | Siemens (vendor): 86.8% | 10.1 |
| Guard subtype + age, group alpha = 0.20 | 91.1% | 42.3% | 60+ (age_band): 83.4% | 13.7 |
| Guard subtype + age + vendor, group alpha = 0.10 | 95.6% | 23.2% | TN (subtype): 92.4% | 7.3 |
| Guard subtype + age + vendor, group alpha = 0.15 | 93.1% | 33.1% | 60+ (age_band): 88.0% | 10.5 |
| Guard subtype + age + vendor, group alpha = 0.20 | 91.2% | 41.9% | 60+ (age_band): 83.5% | 13.6 |

### TPR (sensitivity) by group

| Strategy | HR+/HER2+ | HR+/HER2- | TN | 40-49 | 50-59 | 60+ | <40 | GE | Philips | Siemens |
|---|---|---|---|---|---|---|---|---|---|---|
| Pooled threshold, alpha = 0.10 (frozen rule) | 88.5% | 98.3% | 82.8% | 88.9% | 94.3% | 80.5% | 93.4% | 93.9% | 84.5% | 85.2% |
| Pooled threshold, alpha = 0.08 | 91.0% | 99.2% | 86.5% | 91.3% | 96.0% | 83.2% | 95.4% | 95.6% | 89.5% | 87.0% |
| Pooled threshold, alpha = 0.06 | 95.1% | 99.8% | 89.4% | 92.0% | 97.9% | 89.5% | 96.4% | 96.5% | 94.2% | 90.7% |
| Pooled threshold, alpha = 0.05 | 97.4% | 99.9% | 90.4% | 92.4% | 98.8% | 91.9% | 96.9% | 96.9% | 95.6% | 92.5% |
| Full Mondrian by subtype, alpha = 0.10 | 92.4% | 90.4% | 91.5% | 84.2% | 94.3% | 87.5% | 91.6% | 93.3% | 85.2% | 84.3% |
| Guard subtype + age, group alpha = 0.10 | 94.6% | 98.8% | 92.3% | 93.4% | 96.0% | 92.8% | 95.6% | 96.9% | 94.8% | 89.7% |
| Guard subtype + age, group alpha = 0.15 | 90.5% | 98.4% | 88.3% | 90.6% | 95.0% | 87.4% | 94.8% | 95.4% | 90.8% | 86.8% |
| Guard subtype + age, group alpha = 0.20 | 88.8% | 98.3% | 84.6% | 89.2% | 94.4% | 83.4% | 93.6% | 94.4% | 86.8% | 85.4% |
| Guard subtype + age + vendor, group alpha = 0.10 | 97.0% | 99.7% | 92.4% | 93.6% | 98.0% | 93.8% | 95.6% | 96.9% | 95.1% | 93.0% |
| Guard subtype + age + vendor, group alpha = 0.15 | 91.7% | 99.0% | 88.4% | 90.9% | 95.9% | 88.0% | 94.8% | 95.4% | 91.3% | 88.4% |
| Guard subtype + age + vendor, group alpha = 0.20 | 88.9% | 98.3% | 84.7% | 89.3% | 94.4% | 83.5% | 93.7% | 94.4% | 87.0% | 85.6% |

## Matched-specificity comparison

For each guard, the pooled threshold (interpolated on the pooled-α sweep) with the same overall specificity, and the worst-group TPR it would give:

| Guard | Specificity | Worst-group TPR (guard) | Worst-group TPR (pooled, same specificity) | Difference (pts) |
|---|---|---|---|---|
| Full Mondrian by subtype, alpha = 0.10 | 33.0% | 84.2% | 84.8% | -0.6 |
| Guard subtype + age, group alpha = 0.10 | 25.1% | 89.7% | 89.8% | -0.0 |
| Guard subtype + age, group alpha = 0.15 | 34.9% | 86.8% | 83.5% | +3.3 |
| Guard subtype + age, group alpha = 0.20 | 42.3% | 83.4% | 81.1% | +2.3 |
| Guard subtype + age + vendor, group alpha = 0.10 | 23.2% | 92.4% | 90.2% | +2.2 |
| Guard subtype + age + vendor, group alpha = 0.15 | 33.1% | 88.0% | 84.7% | +3.3 |
| Guard subtype + age + vendor, group alpha = 0.20 | 41.9% | 83.5% | 81.3% | +2.2 |

## Reading

- Pooled threshold, α = 0.10 (frozen rule): worst group 60+ at 80.5% TPR with specificity 44.6%.
- Guards that beat a matched pooled threshold by more than 1 point of worst-group TPR: Guard subtype + age, group alpha = 0.15 (+3.3 pts at 34.9% specificity); Guard subtype + age, group alpha = 0.20 (+2.3 pts at 42.3% specificity); Guard subtype + age + vendor, group alpha = 0.10 (+2.2 pts at 23.2% specificity); Guard subtype + age + vendor, group alpha = 0.15 (+3.3 pts at 33.1% specificity); Guard subtype + age + vendor, group alpha = 0.20 (+2.2 pts at 41.9% specificity).
- **Simplest effective fix.** The weakest group reaches at least 89% TPR once the pooled α is 0.06: worst group TN at 89.4%, overall TPR 94.7%, but overall specificity falls from 44.6% to 26.3%.
- **Caution on the size of the differences.** The 2 to 3 point advantages are small, they come from re-splits of the same 347 patients (so they are not independent samples), and a worst-group value is a minimum over noisy group estimates; no significance test is attached. Treat them as 'guards may help modestly', not as proof.
- The result can change with more data per group: the guards are fitted on about 170 patients per half, and several groups (HR-/HER2+, Asian, single arms) are too small to guard at all.
- **What this means for deployment.** If a site wants stronger protection for the weakest groups, a stricter pooled α is the simplest tested option; a guard is justified only where this table shows it wins. Either way the choice is clinical (patients cleared vs risk of a wrong clearance) and is documented in the risk register.
