# Evaluation plan, sources of bias and sources of variation

FUTURE-AI **General 4** (evaluation plan), **Fairness 1-2** (sources of bias, attributes), **Robustness 1** (sources of variation), **Universality 3-4** (external and local validation).

## Principles already followed

- Test data separated from training: frozen split (seed 2026), the model and threshold frozen at tag `tier3-freeze` before any external look; no re-generation of the split.
- External validation on cohorts distinct from training (I-SPY 1, NACT-Pilot), each opened once under a pre-registered plan (`reports/tier4_preregistration.md`, `e2_nact_preregistration.md`).
- Every look at held-out outcomes is logged (`reports/test_access_log.csv`); new analyses use calibration data, re-splits, external cohorts or simulation and are labelled post hoc.
- Metrics chosen for the decision, not only discrimination: miss rate (1 - sensitivity) with exact CI, specificity ("yield"), NPV, calibration, decision curves, and re-split variance (single splits are unreliable: yield ranged 23% to 52% over 200 re-splits).
- Reference methods: published-style multi-feature model (B2), FTV volume (B1), radiomics (B3), nnU-Net volume (B4), a conventional Youden cut-off, and the radiologist's response call (R1).

## Plan for a new hospital (summary of `reports/h7_mnj_protocol.md`)

Phase A retrospective on consecutive patients; Phase B silent prospective run with no effect on care. Primary endpoint: miss rate at the 10% target with a Clopper-Pearson CI; about 62 residual cases give an upper bound of 0.20, about 185 give 0.15. Secondary: specificity, NPV, subgroup miss rates, calibration, deferral rate, agreement with the radiologist. Success: miss rate at or below 10% with an upper bound at or below 0.20 after local recertification, a useful share of pCR cleared, and no monitor alarm. The analysis plan and threshold procedure are registered before outcomes are seen. Added by the FUTURE-AI work: calibration intercept update (`reports/y2c_calibration_transfer.md`), QC flag rate, subgroup reporting, sensitivity analysis with the no-late-phase model.

## Sources of bias (Fairness 1) and attributes collected (Fairness 2)

| Source | Where it may bite | Attribute / data collected | Tested |
|---|---|---|---|
| Tumour subtype | Pooled threshold; pCR rate differs by subtype | HR, HER2 status | Yes (Y1, A3) |
| Age | Smaller residual tumours and lower background enhancement in women 60+ | age at screening | Yes (Y1, H8) |
| Race and ethnicity | Under-representation (Black 118, Asian 68 of 985 in I-SPY 2); all data from US trials | race, ethnicity | Yes, descriptive (Y1); Asian group too small |
| Sex / gender | All patients are female; cannot be assessed | none | No |
| Socioeconomic status, geography, comorbidity, disability | Not recorded in the public data | none | No (gap) |
| Scanner vendor and field strength | Siemens and Philips miss rate 14-17% vs GE 5-6% | vendor, model | Yes (C3, E3, Y1) |
| Trial site and era | I-SPY 1 older, 3-6 phases | collection, visits | Yes (E3) |
| Treatment arm | HER2-targeted arms 0.16; immunotherapy arm 0 of 33 | arm | Yes (H2, Y1; confounded with subtype) |
| Annotation | FTV and VOI from trial readers; expert T0 masks from MAMA-MIA; automatic outline Dice 0.83-0.86 | outline source | Yes (H1) |
| Label | pCR includes nodal status; breast MRI cannot see nodes | pathology | Disclosed (R15) |
| Feature selection | BPE proxy depends on site-specific masks | feature definition | Yes (pre-specified exclusion) |

Collection of these attributes at a new site requires consent and ethics approval and a balance with re-identification risk (see `regulatory_ethics_societal.md`).

## Sources of variation (Robustness 1) and where each is tested

| Source of variation | Example | Tested in |
|---|---|---|
| Scanner / protocol | vendor, field strength, DCE phases and timing, resolution | C3, E3, P4 (no late phase), X8 (13 shifts), Y3, Y3b |
| Image noise, blur, bias field, enhancement strength | acquisition quality | X8, Y3 |
| Late-phase kinetics | timing of the "late" phase | X8, Y3, Y3b (main weakness; fixes tested) |
| FTV threshold and segmentation error | different PE threshold, reader variation | Y3 (random 10-30%, systematic x0.8 / x1.25) |
| Missing or failed inputs | registration failure, no outline | C1, Y3, Y3b, Y6 |
| Patient mix | more triple-negative disease, older women | S2, H8 |
| Annotation source | expert vs automatic outline | H1 |
| Repeatability | same scan, different training seed | Y3 (seed agreement 92.4%); scan-rescan not possible with these data |
| Adversarial manipulation | tampering with inputs or weights | not tested (R14: integrity hashes planned) |

## Not yet done (needs the target hospital)

Local clinical validity (Universality 4); usability and clinical utility (Usability 4-5); inter-reader study; scan-rescan repeatability; evaluation of explanations with clinicians. They are the content of the silent-phase protocol and of the roadmap in `reports/future_ai_checklist.md`.
