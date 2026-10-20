# H7: validation protocol for a new hospital (MNJ Institute of Oncology), draft (19 Oct 2026)

**Purpose.** A concrete plan for testing ANCHOR on patients from a new hospital, written for MNJ but applicable to any site. Every step uses a tool this project has already built and tested; the evidence is cited in brackets. No MNJ data are expected for the course project. This document is the "clinical translation" part of the report.

## 1. Question and design
- **Question.** At MNJ, does ANCHOR's certified rule-out keep its miss rate (≤ 10% of residual cancers cleared), and what share of patients without residual cancer does it clear?
- **Design.**
  - Phase A: retrospective, consecutive patients.
  - Phase B: prospective "silent" run, where ANCHOR's output is recorded but not shown to the treating team.
  - No clinical decision depends on ANCHOR during validation.
- **Pre-registration.** The analysis plan, α and the thresholds procedure are fixed and committed before any MNJ outcome is looked at, as for E2 / G7 here.

## 2. Patients and data
- **Eligibility:**
  - breast cancer treated with neoadjuvant chemotherapy;
  - breast MRI before treatment (T0) and before surgery (T3);
  - surgery at MNJ with pathology report (ypT, ypN; RCB if available);
  - receptor status (HR, HER2).
- **MRI.** Dynamic contrast-enhanced, with at least pre-contrast + one early post-contrast phase. A late phase is *not* required: the abbreviated-protocol ANCHOR keeps the guarantee [x6_p4_summary, p4_abbreviated]. A mid-treatment scan (about 12 weeks), if available, enables the staged rule [h2_h3_summary].
- **Tumour outline at T0.**
  - A radiologist's contour (the expert input ANCHOR was built on), or
  - the automatic nnU-Net outline: H1 found the fully automatic pipeline as good as the expert one (cal 32% vs 33% cleared; I-SPY 1 8/82 missed either way) [h1_summary]. Because the segmenter has not seen MNJ scanners, a radiologist checks the automatic T0 outline on the first 20 cases (Dice vs a quick manual contour; switch to manual outlines if the median is < 0.7).
- **Ethics and data handling.** Institutional ethics committee approval; de-identified DICOM and pathology exported locally; no identifiable data leave MNJ.

## 3. Procedure
1. **Run the pipeline** (`anchor.pipeline`): registration T0 → T3, tumour bed, features, CNN, fused score.
   - **Defer** any patient whose registration QC fails (warped-VOI Dice < 0.1) to standard work-up [c1_summary].
2. **Before any MNJ outcome is known: adjust for the subtype and age mix** (age-mix weighting kept FNR ≤ 0.10 in older populations [h8_summary]).
   - Compute MNJ's receptor-status mix (expected to have more TN than I-SPY 2; an Indian meta-analysis reports about 30%).
   - Use the label-free mix-weighted threshold, which kept FNR ≤ 0.10 in all simulated mixes, including an illustrative Indian mix, for ≤ 4 points of yield [s2_summary].
3. **Local recertification.** After the first about 30 patients with known pathology (about 22 with residual disease at I-SPY-1-like prevalence), switch to a threshold calibrated on MNJ's own patients. Recalibrate as more arrive.
   - Evidence: local CRC repaired a broken guarantee from FNR 0.22 to 0.08–0.09 with 30 patients; pooling with I-SPY 2 did not [a1_summary].
4. **Online monitoring.** Run the anytime-valid e-process on every new patient with known pathology. It flagged broken models after a median of 66–75 patients and almost never raised a false alarm on ANCHOR [a1_summary]. On an alarm, stop and recertify.
5. **Optional second reader.** Record the radiologist's response call (complete response yes / no).
   - In I-SPY 1, requiring both ANCHOR and the radiologist to agree missed 2 of 82 residual cancers (NPV 0.82) [r1_summary].
   - This combined rule inherits ANCHOR's guarantee and is the strongest MRI-only rule we found.
6. **Biopsy step in any future clinical use.** "Cleared" means referral for image-guided biopsy, not omission of surgery. With a 50%-sensitive biopsy, the pathway missed 2–4% of residual cancers [a5_summary].

## 4. Endpoints and sample size
- **Primary:** observed miss rate (FNR) among residual-cancer patients at α = 10%, with a Clopper–Pearson 95% CI.
- **Sample size** (if the true miss rate is 10%) [f1_summary]:

  | Goal | Residual-cancer cases needed | Total patients (at 70–80% residual) |
  |---|---|---|
  | 95% upper bound ≤ 0.20 | about 62 | about 80–90 |
  | 95% upper bound ≤ 0.15 | about 185 | about 230–265 |

- **Secondary:**
  - % of pCR patients cleared; NPV;
  - miss rate in TN, HER2+ and women ≥ 60 (the groups with weaker protection [a3_summary, h2_h3_summary]);
  - the combined ANCHOR + radiologist rule;
  - the staged 12-week rule, if mid-treatment scans exist;
  - deferral rate.

## 5. What would count as success
1. The recertified rule's miss rate is ≤ 10% with an upper 95% bound ≤ 0.20 (about 62 residual cases).
2. It clears a meaningful share of pCR patients (I-SPY 2: about 33%, I-SPY 1: 60%).
3. The monitor raises no alarm.

If the subgroup miss rates in TN / HER2+ / ≥ 60 exceed 0.15, report them and consider subgroup-specific recertification once enough local cases exist (A3 showed this needs about 60+ residual cases per group).

## 6. Known limits to state upfront
- **NPV is about 0.7** in our cohorts: about 1 in 4 cleared patients still has residual disease. That is why the clinical use is triage to biopsy.
- **The ANCHOR score is not prognostic** for recurrence [h6_summary].
- **Population.** ANCHOR was developed on US trial patients (I-SPY 2). Both external tests were in the same trial network, so MNJ would be the first test in a different population and health system.
