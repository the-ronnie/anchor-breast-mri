# FUTURE-AI mapping: ANCHOR against the 30 recommendations

Guideline: Lekadir et al., *FUTURE-AI: international consensus guideline for trustworthy and deployable artificial intelligence in healthcare*, BMJ 2025 (six principles, 30 recommendations; text read from the authors' preprint, arXiv 2309.12325).
Status: ✅ done as far as the project can do it without clinicians or a hospital · ◐ partly done (what is missing is stated) · ✗ not done (needs end-users or a hospital).
Count: **11 ✅, 17 ◐, 2 ✗.** The analyses (Y1 to Y6) are post hoc and logged in `reports/test_access_log.csv`. Documents are in `docs/future_ai/`.

## Summary table

| # | Recommendation | Status | Evidence | What is missing |
|---|---|---|---|---|
| **General 1** | Engage stakeholders continuously | ◐ | `docs/future_ai/stakeholder_log.md`: course team, one clinical partner (outline, reply) | No co-design with radiologists, surgeons or oncologists; no patient representative, ethicist or lawyer |
| **General 2** | Ensure data protection | ◐ | On-site design; pseudonymous log (`src/anchor/audit_log.py`, tests); no patient-level data in the repo; `regulatory_ethics_societal.md` | DICOM de-identification tool not built; no data protection impact assessment; no cybersecurity review |
| **General 3** | Measures to address AI risks | ✅ | `docs/future_ai/risk_register.md` (18 risks) with mitigations implemented and evaluated: QC (`qc.py`), recertification (A1), no-late-phase model, calibration protocol, monitoring | Residual risks R1-R4 and R16 need a prospective local study |
| **General 4** | Define an adequate evaluation plan | ✅ | `docs/future_ai/evaluation_plan.md`; frozen split, pre-registrations, access log, reference methods (B0-B4, Youden, radiologist), metrics with CIs, `reports/y5_sens_spec.md` | The local plan is a protocol (H7), not yet run |
| **General 5** | Comply with AI regulations | ◐ | `regulatory_ethics_societal.md` (CDSCO software guidance July 2026, ICMR 2023, DPDP); research use only | No classification, no regulator contact; legal review needed |
| **General 6** | Application-specific ethical issues | ◐ | `regulatory_ethics_societal.md` (harm, autonomy, equity, transparency) | No ethicist involved; ethics committee approval not yet sought |
| **General 7** | Social and societal issues | ◐ | `regulatory_ethics_societal.md`; risks R16, R17 | No study of workforce or access effects |
| **Fairness 1** | Define sources of bias | ✅ | `evaluation_plan.md` table (subtype, age, race, ethnicity, vendor, site, arm, annotation, label, features) | Socioeconomic, geographic and comorbidity sources cannot be examined with public data |
| **Fairness 2** | Collect individual and data attributes | ◐ | age, race, ethnicity, arm, subtype, vendor, collection analysed (`y1_fairness.md`) | Sex/gender (all female), socioeconomic status, comorbidities not recorded; collection at a new site needs consent and ethics |
| **Fairness 3** | Evaluate fairness (metrics, mitigation, report remaining bias) | ✅ | `reports/y1_fairness.md` (TPR, FPR / specificity, parity, equalised-odds gaps by 6 attributes, 200 re-splits); `y1b_fairness_guards.md` (Mondrian, guards, stricter alpha, matched-specificity benchmark); A3, S2, H8; bias disclosed on leaflet | Gaps persist (TPR 81% age 60+, 83% triple-negative, 85% Philips / Siemens at the frozen rule); stricter alpha closes them for about 18 points of specificity; small groups cannot be judged |
| **Universality 1** | Define clinical settings | ✅ | `docs/future_ai/intended_use.md` | Settings confirmed with clinicians |
| **Universality 2** | Use existing standards | ◐ | DICOM (pydicom / highdicom), TCIA / IDC, TRIPOD+AI and CLAIM draft checklists, nnU-Net, MONAI | No ontology (SNOMED CT) or HL7 FHIR output; TRIPOD+AI / CLAIM forms are drafts |
| **Universality 3** | Evaluate using external data (mitigate limited generalisability) | ✅ | I-SPY 1 (one shot) and NACT-Pilot (pre-registered); internal-external by vendor and site (E3); mitigation tested: harmonisation (C3b), mix weighting (S2 / H8), recertification (A1), calibration transfer (`y2c`) | Both external cohorts are from the same US network; no non-US or multi-country data |
| **Universality 4** | Evaluate local clinical validity; recalibrate | ◐ | Procedure and tools: A1 (about 30 patients), `y2c` (intercept update), monitor, H7 protocol, simulated on I-SPY 1 as the new site | Not run at a real local site (needs MNJ data after ethics approval) |
| **Traceability 1** | Implement risk management | ✅ | `risk_register.md` (likelihood, severity, mitigation, status, monitor) | First version; no external review |
| **Traceability 2** | Provide documentation | ✅ | Leaflet, technical document (`docs/future_ai/`), paper, data card, risk register | TRIPOD+AI and CLAIM forms still drafts; leaflet not tested with users |
| **Traceability 3** | Continuous quality control, with calibrated uncertainty | ✅ | `src/anchor/qc.py` validated on real data (`y6_qc_validation.md`: defers 1.4% in-distribution, reproduces the C1 effect); uncertainty and confidence analysed and the calibration fix evaluated (`y2`, `y2b`, `y2c`) | Uncertainty is limited: no label-free signal was shown to catch wrong clearances (`y2b`); calibrated probabilities only after local data |
| **Traceability 4** | Periodic auditing and updating | ◐ | Plan with triggers (`governance_monitoring_plan.md`); tools `scripts/audit_report.py`, `anchor.monitor` (e-process, PSI), tested | Never run on a real deployment log |
| **Traceability 5** | AI logging | ◐ | `src/anchor/audit_log.py` (pseudonymous JSON lines, outcomes, overrides, issues) with tests | Not integrated with a hospital system |
| **Traceability 6** | AI governance | ◐ | Roles, responsibilities, update and incident process in `governance_monitoring_plan.md` | Roles unassigned; liability, insurance and compensation undefined |
| **Usability 1** | Define user requirements | ◐ | Drafted in `intended_use.md` from the project's findings and the clinical partner's reply | Not confirmed by interviews with users |
| **Usability 2** | Human-AI interaction and oversight | ◐ | Three-band answer, human review, override and logging, QC prompts; local Gradio demo (`app/anchor_demo.py`) | No hospital interface; not tested |
| **Usability 3** | Provide training | ◐ | `docs/future_ai/user_guide.md` (first version) | Not tested with users; no hands-on sessions |
| **Usability 4** | Evaluate clinical usability | ✗ | none | Needs a usability study with representative end-users |
| **Usability 5** | Evaluate clinical utility and safety | ✗ | Only simulations: biopsy-pathway analysis (A5), radiologist comparison (R1), decision curves | Needs a prospective study (silent phase first) and eventually a trial |
| **Robustness 1** | Define sources of data variation | ✅ | `evaluation_plan.md` inventory with where each source is tested | Adversarial attacks not examined |
| **Robustness 2** | Train with representative data | ◐ | Trained on 865 patients from multiple sites and 3 vendors; flips and intensity augmentation; kinetic augmentation tested (`y3b`) | No non-US data; augmentation not adopted into the frozen model |
| **Robustness 3** | Evaluate robustness; test mitigation | ✅ | X8, `y3_robustness.md`, `y3b_robustness_fixes.md` (no-late-phase variant, kinetic augmentation, local recertification, defer-on-missing, no-bed fallback shown unsafe); repeatability across seeds (92.4% agreement) | Scan-rescan repeatability needs repeat scans; image-level (not feature-level) tests of the fixes |
| **Explainability 1** | Define explainability needs | ◐ | Drafted in `intended_use.md` (goals: local and global; approach: exact tabular contributions at group level, CNN occlusion; limits stated) | Needs confirmation with clinicians |
| **Explainability 2** | Evaluate explainability (quantitatively, then with users) | ◐ | Tabular: exactness, coverage (R² 0.96), deletion test, stability, clinical coherence (`y4_explainability.md`); CNN: occlusion with flip and randomisation checks, Grad-CAM shown unfaithful and withdrawn (`x5b_summary.md`); **deletion / insertion test on 60 calibration patients (`y4b_occlusion_faithfulness.md`): top-ranked cubes lower the score 0.109 more than random cubes, in 60 of 60 patients** | Qualitative evaluation with clinicians not done; the test shows faithfulness to the network, not clinical correctness |

## What changed in the model or code because of this work

1. **Quality control module** (`src/anchor/qc.py`) with real-data validation; one rule was found wrong (sphericity above 1 is not an error) and fixed before use.
2. **Seed disagreement downgraded** from a deferral rule to a review note by default (not reliably informative; large specificity cost).
3. **Calibration protocol**: no probability at day 0; intercept update after about 40 labelled local patients (`y2c`).
4. **Kinetic-shift remedy**: no-late-phase model recommended where late-phase timing differs; local recertification as the general remedy.
5. **Group explanations** (`anchor.explain.group_contributions`) because feature-level explanations are only moderately stable.
6. **Logging, audit and monitoring tools** (`audit_log.py`, `monitor.py`, `scripts/audit_report.py`) with 17 unit tests.
No change was made to the frozen model, its weights or its threshold.

## Negatives that were re-checked before being reported (and what changed)

- *Noise augmentation does not help*: first tested against FTV-volume noise only; that was not the weakness. Retested against kinetic shifts: it fixes the external shift but destabilises the test split (`y3b`).
- *Recalibration helps*: only within I-SPY 2; fails on I-SPY 1 (different residual rate). The prevalence shift alone does not fix it; a local intercept does (`y2c`).
- *Seed averaging explains the under-confidence*: tested and rejected (single seeds are as under-confident).
- *Label-free uncertainty catches wrong clearances*: tested with five signals, per-budget permutation tests and pooled AUROC; no signal shown to help, a modest benefit cannot be excluded at 24 events (`y2b`). A sign error in my first run was found and corrected.
- *Missing bed features are dangerous*: true only when missing for every patient; individual failures barely matter; the "no bed" fallback is unsafe externally (`y3b`).
- *Group guards fix fairness*: only modestly better than simply tightening the pooled threshold at equal specificity (`y1b`).

## Roadmap (what remains, in order of what we can do ourselves)

| Item | Needs | Closes |
|---|---|---|
| DICOM de-identification tool (headers, burned-in text, dates), with validation on public DICOM | us | General 2 |
| Hospital-facing interface (decision band, bed overlay, override, logging) | us, then clinicians' feedback | Usability 2 |
| Clinician interviews and requirement confirmation; usability test | partner clinicians | Usability 1, 4; Explainability 1 |
| Ethics approval, data-sharing agreement, data protection impact assessment | partner hospital, legal | General 2, 5, 6 |
| Local validation, recertification and silent phase on the partner's data | ethics approval | Universality 4; Usability 5; Fairness 2 (local attributes) |
| Scan-rescan repeatability | repeat acquisitions | Robustness 3 |
| Patient and public involvement; regulatory classification | partner, regulator | General 1, 5, 7 |
