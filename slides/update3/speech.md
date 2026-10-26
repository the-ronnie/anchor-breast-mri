---
title: "Project update 3: speech"
subtitle: "When Can Surgery Be Safely Avoided? · about 8–9 minutes"
geometry: margin=2.2cm
fontsize: 11pt
---

## Title slide (≈ 15 s)

Good morning. This is our third update on the ANCHOR project: using MRI before and after chemotherapy to find breast-cancer patients who may have no cancer left, so that they could be sent for a targeted biopsy instead of going straight to surgery.

## 1. Work completed till week 3 (≈ 45 s)

Quickly, where we are. In week 1 we wrote the proposal, set up the cluster, ran first baselines on 187 patients, and saw that a pretrained tumour segmenter keeps finding "tumour" even after chemotherapy. In week 2 we processed all 865 I-SPY 2 patients, built the model, set its decision threshold with conformal risk control, and froze it.

This week we tested the frozen model. Three things: a one-shot test on a different trial, I-SPY 1, with the analysis plan written before we unlocked its labels; an audit by tumour subtype; and a close look at every cancer the model wrongly cleared.

## 2. Recap: the frozen ANCHOR model (≈ 1 min)

A reminder of how ANCHOR works, on one real patient. We take the MRI before chemotherapy (a) and before surgery (b), and register the first onto the second (c). That lets us carry the original tumour outline forward as a *tumour bed*, the yellow region in (d), and measure how much enhancing tissue is left inside it. A Siamese CNN looks at the same region on both scans (e). Both scores are combined, and the patient is cleared only if the combined score is below a calibrated threshold (f). This patient's score is above it, so not cleared, which is correct: there was residual cancer at surgery.

On the right are the numbers for the final frozen model, the tabular features plus the CNN. Last week we showed the tabular model alone on the test set; this is the combined model. On 175 held-out patients its AUROC is 0.846; it missed 5.2% of residual cancers, under the 10% target, while clearing 32% of cancer-free patients. For comparison, a standard Youden cut-off on the same kind of score would have missed 31%. That is why we calibrate the threshold rather than pick the "optimal" cut-off.

## 3. External test on I-SPY 1 (≈ 1.5 min)

This is the main result of the week. I-SPY 1 is an earlier trial, with older scanners and fewer contrast phases. We wrote down the analysis plan first, then scored the frozen model once, with the threshold fixed on I-SPY 2, no re-tuning.

ANCHOR's AUROC was 0.847, the same as on I-SPY 2. It missed 9.8% of residual cancers, right at the 10% target, and cleared 60% of cancer-free patients. So the pre-registered claim held.

The other rows are the lesson. The tabular core alone missed 12.2%; its confidence interval still includes 10%, so the target is not rejected. But the two models that use a background breast-tissue enhancement feature, BPE, broke the target at 22 to 23%, and so did the volume-only baseline at 34%. BPE is defined with site-specific breast-tissue masks, so it means something different in another trial. The model we had pre-specified without those features is the one that transferred.

## 4. Subgroup audit (≈ 1 min)

Here we split the miss rate by tumour subtype, dark blue for the I-SPY 2 test set and teal for I-SPY 1, with the 10% target as the red line. The counts on the right are missed over residual cancers, and the share of cancer-free patients cleared.

Overall both cohorts sit at or below the target. But it is uneven. In HR-positive, HER2-negative disease almost nothing is missed: 0 of 56 and 1 of 48. In triple-negative disease the miss rate is around 14 to 16%, and in HR-negative, HER2-positive disease it is 1 of 5 and 3 of 6, though those groups are very small. These are exactly the subtypes where complete response is most common, so this is where a rule-out would be used most, and where it protects least.

## 5. The 14 wrongly cleared cancers (≈ 1.5 min)

Across the two test sets, 14 patients with residual cancer were cleared: 6 on the I-SPY 2 test set and 8 on I-SPY 1. We looked at every one.

This example is from I-SPY 1. Before chemotherapy there is a clear tumour, in green. Before surgery we see the tumour bed in yellow, and on the right the contrast enhancement: nothing bright is left in the bed. The enhancing-tissue volume is zero. Pathology still found residual cancer. Its score was 0.462, just below the threshold of 0.476.

That pattern holds for all of them. 12 of the 14 are triple-negative or HR-negative HER2-positive. All 14 had almost no residual enhancement in the bed, at most 0.06 mL. In 3 of them, the registration between the two scans had failed.

And these misses matter. On I-SPY 1, where we have more detailed pathology and follow-up, 6 of the 8 had substantial residual disease, RCB II or III, and 4 relapsed or died. Patients who were cleared did not do better overall: 5-year recurrence-free survival was 65% versus 72%, not a significant difference.

## 6. Overall results at the end of week 3 (≈ 1 min)

Putting it together. On the calibration set, averaged over repeated half-splits, the miss rate is 9.7% with 33% cleared. On the held-out test set, 5.2% with 32% cleared. And on the external I-SPY 1 trial, 9.8% with 60% cleared.

What holds: the miss rate stays at the 10% target on held-out and external data; a standard cut-off would have missed 31%; and transportable features transfer while site-specific ones do not.

The limits: the negative predictive value is 0.69 to 0.76, so a quarter to a third of cleared patients still have some disease. This is a triage to biopsy, not a way to skip surgery. Protection is weaker in triple-negative and HER2-positive disease. And the misses are clinically serious.

## 7. Plan for next week (≈ 45 s)

Next week is about what a new hospital would need. Four experiments: first, a second external test on the NACT-Pilot cohort, again pre-registered. Second, decision curves and re-split variance, to check clinical usefulness and how stable the numbers are. Third, how many labelled local patients a hospital needs to re-check the threshold, and how to monitor the miss rate after deployment. Fourth, whether problematic features like BPE can be caught without any outcome data.

Thank you. We are happy to take questions.

---

### Likely questions

- **Why 10%?** It was fixed in advance as the tolerated share of missed residual cancers. The method controls the *expected* miss rate at that level; it is not a guarantee for every individual patient or every small subgroup.
- **Why are the test numbers different from last week?** Last week's test slide showed the tabular model alone; this deck shows the final frozen model (tabular + CNN), which was frozen before any external test.
- **Is 60% cleared on I-SPY 1 better than on I-SPY 2?** Not directly comparable: I-SPY 1 has a different case mix and fewer cancer-free patients (30), so its yield is less precise.
- **Why did the volume-only model break?** Our best explanation (not a tested result): I-SPY 1 used site-specific enhancement thresholds for tumour volume, so raw volume means something slightly different there. Several of ANCHOR's tumour-bed features are measured relative to the patient's own pre-treatment tumour, which makes them less sensitive to such differences.
