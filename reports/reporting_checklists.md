# Reporting checklists: TRIPOD+AI and CLAIM (draft, 18 Oct 2026)

These map each checklist topic to where the project addresses it. The item wording is paraphrased and grouped by section. Before submission, tick the official forms against this map:
- TRIPOD+AI: Collins et al., BMJ 2024;
- CLAIM 2024 update: Tejani et al., Radiology: AI 2024.

Status: ✅ done · ◐ partly · ✗ not applicable or gap (with reason).

## TRIPOD+AI (prediction-model development and validation)

| Section | Topic | Status | Where / note |
|---|---|---|---|
| Title / abstract | Identify as development + external validation of an AI prediction model; target population, outcome | ◐ | Report draft `report/ANCHOR_report_draft.md`; final title to be fixed |
| Introduction | Clinical context, intended use (triage to biopsy after NAC), existing models | ✅ | Proposal (`docs/`), PROJECT_PLAN.md, report draft |
| | Objectives: development vs validation | ✅ | STATUS.md, tier gates |
| Methods: data | Sources (I-SPY 2, I-SPY 1, NACT-Pilot, ACRIN-6698 DWI), dates, settings | ✅ | reports/DATA_CARD.md |
| | Eligibility, CONSORT-style flow | ✅ | DATA_CARD.md, reports/fig_consort.png |
| | Data preparation: VOLSER decode, registration, tumour bed, crops | ✅ | README.md, src/anchor/pipeline.py, longitudinal.py |
| | Outcome: pCR (ypT0/is ypN0) vs residual disease; assessed by pathology, blind to MRI model | ✅ | DATA_CARD.md; RCB / RFS on I-SPY 1 (C5) |
| | Predictors: definitions, timing (T0–T3), blinding to outcome | ✅ | Feature definitions in pipeline code; data card |
| | Sample size justification | ◐ | Fixed by public data; calibration-set adequacy (DATA_CARD) and subgroup precision (F1 §4) |
| | Missing data handling | ✅ | Training-median imputation; T1 / T2 missingness reported (B, v2) |
| | Analysis: model types, tuning (CV inside train), stacking, conformal thresholds | ✅ | Tier 1–3 gates, v2 pre-registration |
| | Class imbalance | ✅ | Class-balanced BCE (deep); FNR target defined on the residual class |
| | Fairness / subgroups (subtype, vendor, site) | ✅ | A3, C3, E3, S2, forest plot |
| | Model output and decision rule (CRC α = 0.10, staged rule) | ✅ | Tier 2 gate, A8, B4, v2 |
| | Training vs evaluation data differences | ✅ | A6 shift screen, E3, S2 |
| | Ethics | ✅ | Public de-identified TCIA / IDC data under their data-use terms; no new patient contact |
| Open science | Funding, conflicts | ◐ | Course project, no funding; state in report |
| | Protocol / pre-registration | ✅ | In-repo pre-registrations (Tier 4, E2, v2, S2) committed before results; test-access log |
| | Data and code availability | ✅ | Code in repo; data public via TCIA / IDC; derived data in project backup |
| | Patient and public involvement | ✗ | None (course project); state as limitation |
| Results | Participant flow and characteristics per cohort | ✅ | DATA_CARD.md |
| | Model specification (features, coefficients, stacker weights) | ✅ | Tier 3 gate (stacker 0.868 / 0.267), v2_evaluate.py |
| | Performance with CIs: discrimination, calibration, decision metrics | ✅ | Tier gates, F1 (calibration, operating curves), decision curves (Tier 4) |
| | Subgroup performance | ✅ | Forest plot, A3, S2 (descriptive, F1 §4) |
| | Comparison with current practice | ✅ | R1 (radiologist rCR) |
| Discussion | Interpretation, limitations, generalisability, intended use | ◐ | Report draft; limitations listed in each summary |

## CLAIM (AI in medical imaging)

| Section | Topic | Status | Where / note |
|---|---|---|---|
| Title / abstract | AI method, imaging modality (breast DCE-MRI), task | ◐ | Report draft |
| Introduction | Scientific and clinical background; study goals | ✅ | Proposal, report draft |
| Methods: design | Retrospective, multi-cohort, development + external | ✅ | STATUS.md |
| Data | Sources, inclusion / exclusion, preprocessing, de-identification | ✅ | DATA_CARD.md, pipeline code |
| | Image acquisition: vendors, field strength, phases | ✅ | reports/c3_summary.md (vendor audit), scripts/scanner_table.py, DATA_CARD.md |
| | Missing data, selection of data subsets | ✅ | DATA_CARD.md, CONSORT figure |
| Ground truth | Definition (pathology), source, rationale | ✅ | DATA_CARD.md |
| | Annotation: expert tumour masks (MAMA-MIA), FTV from the trial; who / how | ✅ | DATA_CARD.md; B3 segmentation-shift curve |
| | Inter-reader variability | ✗ | Single trial reading; R1 compares to the trial radiologist's LD |
| Data partitions | Split method, sizes, independence, no leakage | ✅ | splits/ispy2_split_v1.csv (frozen, patient-level); external cohorts untouched until one-shot unlock |
| Model | Architecture (3D ResNet-18 Siamese, logistic models), inputs, pretrained weights | ✅ | src/anchor/models/deep.py; MedicalNet variant (X6) |
| | Software, libraries, versions | ✅ | ADA_SETUP.md (env), README.md |
| Training | Initialisation, augmentation, loss, optimiser, epochs, seeds, model selection | ✅ | deep.py / deep_long.py docstrings; 5 seeds; no early stopping on test |
| Evaluation | Metrics with CIs; statistical tests | ✅ | Tier gates, F1 |
| | Robustness / sensitivity analyses | ✅ | C2 (margins), C3 (vendor), E3 (site), S2 (subtype mix), X8 (synthetic shifts, planned) |
| | Interpretability / explainability | ◐ | X5 (Grad-CAM, occlusion, tabular coefficients): in progress |
| | External validation | ✅ | I-SPY 1 (Tier 4), NACT-Pilot (E2) |
| Results | Flow, demographics / subtype mix per partition | ✅ | DATA_CARD.md |
| | Performance per partition and subgroup; failure analysis | ✅ | Tier 4 failure gallery, C5 |
| Discussion | Limitations, implications for practice | ◐ | Report draft |
| Other | Registration / protocol, data and code availability, funding | ✅ / ◐ | As TRIPOD+AI above |

## Open gaps to close in the report
1. Final title and abstract wording (both checklists).
2. A short ethics / data-use statement and a funding / conflicts statement.
3. No patient and public involvement and no inter-reader study: list as limitations.
4. Interpretability (X5) and synthetic robustness (X8): fill in when done.
