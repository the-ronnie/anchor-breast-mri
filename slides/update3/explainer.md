---
title: "Project update 3: what the slides mean"
subtitle: "When Can Surgery Be Safely Avoided? · a plain-language guide to the week-3 deck"
geometry: margin=2cm
fontsize: 10pt
mainfont: DejaVu Serif
sansfont: DejaVu Sans
colorlinks: true
header-includes:
  - \usepackage{float}
  - \floatplacement{figure}{H}
  - \renewcommand{\arraystretch}{1.25}
---

# The words used everywhere

| Term | Plain meaning |
|:----------------|:-------------------------------------------------------------|
| **pCR** (pathological complete response) | After chemotherapy, the pathologist finds no invasive cancer left at surgery. |
| **Residual** | Some cancer is still there at surgery. |
| **Score** | ANCHOR gives every patient a number from 0 to 1. Higher means cancer is more likely to remain. |
| **Threshold λ = 0.476** | The cut-off. Below it the patient is **cleared** ("likely no cancer left, consider biopsy"); at or above it, surgery as usual. |
| **Missed** (miss rate, false-negative rate) | Of all patients who *really had residual cancer*, the share we wrongly cleared. This is the **safety** number. |
| **pCR cleared** (yield) | Of all patients who *really had no cancer left*, the share we correctly cleared. This is the **usefulness** number. |
| **AUROC** | How well the score *ranks* patients, ignoring the cut-off: the chance that a random residual patient scores higher than a random pCR patient. 0.5 is a coin toss, 1.0 is perfect. |
| **Conformal risk control (CRC)** | The method that picks λ. On a separate calibration set it chooses the highest cut-off that keeps the *expected* miss rate at the 10% target. It is a target for the average, not a promise for every patient or subgroup. |
| **Cohorts** | **I-SPY 2** (865 patients): train 517, calibration 173, test 175. **I-SPY 1** (112 patients): an older, separate trial used only as an external test. |
| **95% CI** | The range the true value probably lies in. With few patients the range is wide. |

# Slide 1: Work completed till week 3

The three columns tell the story so far.

- **Week 1:** proposal, cluster set-up, first baselines on 187 patients. We also found that a standard pretrained tumour segmenter (nnU-Net) keeps "finding tumour" after chemotherapy, even in patients with no cancer left. This is why we follow the **tumour bed** instead of segmenting the post-chemotherapy scan.
- **Week 2:** all 865 I-SPY 2 patients processed; baselines match published numbers; tumour-bed features and the Siamese CNN built; threshold set with CRC; the whole model **frozen**, meaning no more changes before testing.
- **Week 3 (this deck):** testing the frozen model with the external I-SPY 1 test, the subtype audit, and a look at every cancer we wrongly cleared.

# Slide 2: Recap of how ANCHOR works

![The frozen pipeline on one I-SPY 2 patient (slide 2).](fig/recap_pipeline.png){width=62%}

The figure follows one real I-SPY 2 patient (HR+/HER2+):

- **(a)** MRI before chemotherapy (T0) with the tumour outlined.
- **(b)** MRI before surgery (T3).
- **(c)** Registration: the T0 scan is warped to line up with T3 (magenta = T0, green = T3).
- **(d)** The **tumour bed**: the old T0 outline carried onto T3, plus a 5 mm margin (yellow). Cyan is enhancing tissue still present.
- **(e)** The Siamese CNN looks at the same bed region on both scans.
- **(f)** The two scores are combined and compared with the threshold. For this patient the tumour went from 24 mL to 9.1 mL, with 2.1 mL still enhancing inside the bed. The tabular score is 0.73, the CNN score 0.49 and the combined score 0.81. That is above 0.476, so the patient is **not cleared**, which is correct: pathology found residual cancer.

The four numbers on the right are the frozen model on the **175 held-out test patients**:

- **AUROC 0.846:** good ranking.
- **5.2% missed:** 6 of 115 residual cancers cleared, under the 10% target.
- **32% pCR cleared:** 19 of 60 cancer-free patients flagged for a biopsy work-up.
- **31% missed by a Youden cut-off:** Youden is the textbook "best balance" cut-off (it maximises sensitivity + specificity). Chosen that way, it would miss 31% of cancers on the calibration set, against 8.8% with CRC. This is the main argument for choosing the cut-off for safety rather than accuracy.

# Slide 3: External test on I-SPY 1

**Why I-SPY 1 matters.** It is a different, older trial (scans from the 2000s) with different scanners and only 3–6 contrast phases. A test only counts if nothing is tuned to it, so we **wrote the analysis plan and committed it before looking at the I-SPY 1 outcomes** (pre-registration), then ran the frozen model once with λ unchanged.

I-SPY 1 has 112 patients: 82 residual and 30 pCR.

| Model | What it is | Result |
|:--------------|:--------------------|:-------------------------------------------|
| **ANCHOR** | Tumour-bed features + subtype + CNN | AUROC **0.847**, the same as on I-SPY 2 (0.846). Missed **8/82 = 9.8%**, at the target. Cleared **18/30 = 60%** of pCR patients. **Held.** |
| ANCHOR-tab-core | Tabular features only, no CNN | Missed 10/82 = 12.2%. Slightly over 10%, but the CI (6.0–21.3%) includes 10%, so the target is *not statistically rejected*: "held\*". |
| ANCHOR-tab with BPE | Adds a BPE feature | Missed 22.0%: **broken**. |
| B2 "published-style" | The usual literature model, includes BPE | Missed 23.2%: **broken**. |
| B1 volume only | Tumour volume alone | Missed 34.1%: **broken**. |

**What BPE is.** Background parenchymal enhancement: how much the *normal* breast tissue lights up with contrast. In these datasets it is measured with site-specific breast-tissue masks and settings, so a "BPE of X" means something different in another trial, and models that rely on it shift when the hospital changes.

**The lesson.** The model we pre-specified *without* such site-dependent features is the one that transferred: its ranking stayed the same and its miss rate stayed at the target.

# Slide 4: Subgroup audit

![Miss rate by subtype on both test sets (slide 4).](fig/subgroup.png){width=80%}

The 10% target is an **average over all patients**, so we split by tumour subtype to see who is actually protected.

| Subtype | I-SPY 2 test: missed | I-SPY 2 test: pCR cleared | I-SPY 1: missed | I-SPY 1: pCR cleared |
|:----------------|:-----------:|:-----------:|:-----------:|:-----------:|
| HR+/HER2− | 0/56 | 0 of 12 | 1/48 | 1 of 6 |
| HR+/HER2+ | 0/18 | 2 of 11 | 1/9 | 2 of 5 |
| HR−/HER2+ | 1/5 | 9 of 10 | 3/6 | 7 of 7 |
| Triple-negative | 5/36 (14%) | 8 of 27 | 3/19 (16%) | 8 of 12 |

How to read it:

- **HR+/HER2−:** almost nothing is missed, but almost no one is cleared either, because pCR is rare there and the model is cautious.
- **Triple-negative:** the miss rate is about 14–16%, above the target.
- **HR−/HER2+:** 1 of 5 and 3 of 6 missed, but the groups are tiny, so these numbers are very uncertain.
- **The catch:** triple-negative and HER2+ are exactly the subtypes where pCR is common, so the tool would be used most there, and that is where it protects least. This is an honest, important limitation.

# Slide 5: The 14 cancers we wrongly cleared

![One wrongly cleared I-SPY 1 patient (slide 5).](fig/failure_example.png){width=85%}

Across both test sets, 6 (I-SPY 2) + 8 (I-SPY 1) = **14** residual cancers were cleared. We looked at every one.

**The example** (I-SPY 1, HR+/HER2+): left, a clear tumour before chemotherapy (green); middle, the tumour bed before surgery (yellow); right, contrast enhancement after chemotherapy, with nothing bright left in the bed (enhancing volume 0 mL). The score was 0.462, just under 0.476, so the patient was cleared, yet pathology found cancer.

**The pattern across all 14:**

- **12 of 14** are triple-negative or HR−/HER2+.
- **All 14** had almost no enhancement left in the bed (at most 0.06 mL). These cancers are effectively **invisible on contrast MRI**: scattered tiny cells, non-enhancing residue, or disease in the lymph nodes, which our breast region does not cover. No MRI model can see what MRI does not show.
- **3 of 14** had a failed registration: the scans did not line up, so the bed was measured in the wrong place. This is fixable with a quality check that says "do not decide" when registration fails.

**How serious are they?** (I-SPY 1 only, because it has detailed pathology and follow-up)

- **RCB** (residual cancer burden) grades leftover cancer as 0 (none), I (minimal), II (moderate) or III (extensive). **6 of the 8** misses were RCB II–III: real residual disease, not trivial.
- **4 of the 8** later relapsed or died.
- **5-year recurrence-free survival:** the 26 cleared patients had 65% and the 86 not cleared had 72% (p = 0.33, not significant). Even though most cleared patients truly had pCR, the cleared group did *not* do better. "Cleared" must never be read as "good prognosis".

# Slide 6: Overall results at the end of week 3

| Set | Patients | AUROC | Missed | pCR cleared |
|:-------------------------------|:--------:|:-----:|:------:|:-----------:|
| I-SPY 2 calibration (half-splits) | 173 | 0.786 | 9.7% | 33% |
| I-SPY 2 held-out test | 175 | 0.846 | 5.2% | 32% |
| I-SPY 1 (external) | 112 | 0.847 | 9.8% | 60% |

**Half-splits.** The calibration set is used to *set* λ, so measuring on it directly would be optimistic. Instead we split it randomly in half many times, set λ on one half, measure on the other half, and average.

**What holds:**

- The miss rate stays at the target on unseen and external data.
- The usual Youden cut-off would miss 31%.
- Transportable features transfer; site-specific ones (BPE) do not.

**The limits:**

- **NPV 0.69–0.76.** NPV is the share of *cleared* patients who truly had pCR: 19 of 25 = 0.76 on the test set and 18 of 26 = 0.69 on I-SPY 1. A quarter to a third of cleared patients still have some cancer, which is why ANCHOR **selects patients for biopsy** and never skips surgery on its own.
- It is weaker in triple-negative and HER2+ disease.
- The misses are clinically serious (RCB II–III, relapse).

**Why 60% cleared on I-SPY 1 but 32% on I-SPY 2?** I-SPY 1 has only 30 pCR patients and a different subtype mix, including 7 HR−/HER2+ pCRs that were all cleared. The 60% is imprecise and not directly comparable.

# Slide 7: Plan for next week (deploying at a new hospital)

1. **Second external test on NACT-Pilot**, pre-registered like I-SPY 1: does the miss rate hold on a third cohort?
2. **Decision curves and re-split variance.** Decision curves ask whether using the model beats "operate on everyone" across reasonable risk trade-offs. Re-split variance asks how much the numbers change if I-SPY 2 is split differently at random.
3. **Recertification and online monitoring.** How many labelled local patients a new hospital needs to re-check λ, and how to watch the miss rate after deployment so that an alarm fires if it drifts.
4. **Label-free transportability screen.** Can features like BPE, which break at a new site, be detected by comparing feature distributions alone, before any outcomes are known?

# Questions to expect

**"Is 10% a guarantee?"** No. CRC keeps the *expected* miss rate at the 10% target when new patients resemble the calibration patients. Individual subgroups can be worse, which is why we audit subtypes.

**"Why is the test miss rate (5.2%) below 10%?"** The method keeps the miss rate at the target on average, and with 115 residual patients there is natural variation (95% CI 1.9–11.0%).

**"Why is calibration AUROC (0.786) lower than test (0.846)?"** These are small sets of about 173 patients each, so AUROC varies by chance between splits. Re-split variance next week measures exactly this.

**"Does the CNN help?"** It improves ranking (calibration AUROC 0.734 for the B2 baseline vs 0.786 for ANCHOR; DeLong test p = 0.04), but it did not increase how many patients are cleared compared with the tabular core alone.

**"Could this skip surgery?"** No. The NPV is too low on its own. It is meant as the imaging step that decides who gets a biopsy, as in the MD Anderson trial (Kuerer et al., Lancet Oncology 2022).
