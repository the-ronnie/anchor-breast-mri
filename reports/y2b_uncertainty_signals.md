# Y2b: label-free uncertainty signals for deferral (fix for the Y2 finding; post hoc, descriptive)

Among patients the frozen rule clears, how well does each label-free signal rank the wrongly cleared ones (residual cancer)? Deferring a cleared patient sends them to surgery as planned. **Removed** = share of the cleared residual cancers that fall in the deferred set. Random deferral removes a share equal to the budget. p = share of 20,000 random subsets that remove at least as many.

## I-SPY 2 hold-out (cal + test)

Cleared: 54 patients (16 wrongly cleared residual cancers, 38 pCR). tab-core refit as in E3; ood threshold = 99th percentile of training distances (10.46).

| Signal | defer 10%: removed (p) | defer 20%: removed (p) | defer 30%: removed (p) | defer 50%: removed (p) |
|---|---|---|---|---|
| u_deep | 2/16 (0.47) | 4/16 (0.42) | 5/16 (0.56) | 10/16 (0.18) |
| u_tab | 2/16 (0.46) | 3/16 (0.70) | 4/16 (0.79) | 5/16 (0.98) |
| margin | 2/16 (0.47) | 5/16 (0.17) | 6/16 (0.30) | 10/16 (0.19) |
| ood | 2/16 (0.47) | 3/16 (0.71) | 4/16 (0.79) | 7/16 (0.81) |
| regdice | 1/16 (0.84) | 3/16 (0.70) | 5/16 (0.56) | 5/16 (0.98) |
| combined | 3/16 (0.15) | 4/16 (0.42) | 4/16 (0.79) | 8/16 (0.62) |

(`ood` above the training 99th percentile: 0 of 54 cleared patients.)

## I-SPY 1 (external)

Cleared: 26 patients (8 wrongly cleared residual cancers, 18 pCR). tab-core refit as in E3; ood threshold = 99th percentile of training distances (10.46).

| Signal | defer 10%: removed (p) | defer 20%: removed (p) | defer 30%: removed (p) | defer 50%: removed (p) |
|---|---|---|---|---|
| u_deep | 0/8 (1.00) | 0/8 (1.00) | 0/8 (1.00) | 3/8 (0.90) |
| u_tab | 1/8 (0.69) | 1/8 (0.87) | 2/8 (0.81) | 5/8 (0.34) |
| margin | 1/8 (0.69) | 2/8 (0.51) | 2/8 (0.81) | 3/8 (0.90) |
| ood | 0/8 (1.00) | 0/8 (1.00) | 2/8 (0.81) | 6/8 (0.10) |
| regdice | 2/8 (0.21) | 3/8 (0.15) | 4/8 (0.18) | 5/8 (0.34) |
| combined | 0/8 (1.00) | 0/8 (1.00) | 2/8 (0.81) | 5/8 (0.33) |

(`ood` above the training 99th percentile: 0 of 26 cleared patients.)

## AUROC of each signal for identifying the wrongly cleared among the cleared patients

0.5 = no information. Bootstrap 95% CI; one-sided Mann-Whitney p. 'Pooled' ranks signals by percentile within each cohort and combines the two cohorts (24 wrongly cleared of 80 cleared), which gives the most power available.

| Signal | I-SPY 2 hold-out | I-SPY 1 | Pooled (p) |
|---|---|---|---|
| u_deep | 0.57 (0.40–0.73) | 0.30 (0.12–0.52) | 0.48 (0.35–0.61), p = 0.62 |
| u_tab | 0.39 (0.22–0.57) | 0.57 (0.32–0.79) | 0.45 (0.31–0.60), p = 0.75 |
| margin | 0.62 (0.46–0.78) | 0.40 (0.15–0.67) | 0.54 (0.41–0.68), p = 0.27 |
| ood | 0.43 (0.27–0.62) | 0.56 (0.34–0.79) | 0.47 (0.33–0.61), p = 0.64 |
| regdice | 0.43 (0.26–0.62) | 0.63 (0.35–0.88) | 0.50 (0.36–0.64), p = 0.52 |
| combined | 0.48 (0.29–0.66) | 0.50 (0.26–0.74) | 0.49 (0.34–0.63), p = 0.58 |

## Reading

- **Per-budget tests (above) are underpowered** (16 and 8 wrongly cleared patients); the AUROC table uses the whole ranking and both cohorts. No signal has a pooled 95% CI that excludes 0.5.
- **Why this is expected.** The wrongly cleared cancers are those that *look like responders* (tier 4: 12 of 14 are triple-negative or HR-/HER2+, every one has bed residue 0.06 mL or less, 6 of 14 have no enhancing tissue at T3). A model that is confident about them has no internal sign of doubt; seed or bootstrap disagreement and distance from the training distribution measure doubt about the *input*, and these inputs are ordinary.
- **How firm is the negative?** Pooled CIs span roughly 0.35 to 0.68, so a modest benefit (AUROC up to about 0.65) cannot be excluded with 24 wrongly cleared patients; what can be said is that none has been shown to help.
- **What the fix is, then.** Label-free doubt has not been shown to be a safeguard here. The protection that does work is on the threshold side: local recertification with a few dozen labelled patients (A1), the miss-rate monitor, the registration check (C1) and, for the known weak groups, a group guard (see `reports/y1b_fairness_guards.md`). Seed disagreement stays as a cheap flag for the clinician, not as a safety mechanism.
