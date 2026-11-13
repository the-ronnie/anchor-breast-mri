# Governance, logging, auditing and update plan

FUTURE-AI **Traceability 3-6** and **Usability 2**. This is the plan the deploying hospital would adopt; the repository provides the tools, the hospital assigns the roles. Nothing here has run in a hospital yet.

## Roles (to be assigned by the hospital; no names in this document)

| Role | Responsibility |
|---|---|
| Clinical owner (breast radiologist or oncologist) | Intended use, clinical review of audit results, decision to continue, pause or stop |
| Technical owner (medical physics or hospital IT) | Installation, weights integrity, logs, QC thresholds, incident handling |
| Data protection officer | De-identification, access control, retention, breach handling |
| Ethics committee | Approval of the silent-phase study and of any change in purpose |
| Developer team | Model versions, fixes, documentation, support; no access to identifiable data |

## Quality control of inputs and outputs (Traceability 3)

Every case passes `anchor.qc` before an answer is shown: missing or impossible values, empty bed, registration check, number of DCE phases, voxel size, training-range prompts, implausible score. Any DEFER flag withholds the answer. Validation on real patients: `reports/y6_qc_validation.md` (defers 1.4% of in-distribution patients; reproduces the C1 effect on I-SPY 1). Uncertainty is shown as a note (model copies disagree) and as the decision band; probabilities only after local recalibration (`reports/y2c_calibration_transfer.md`).

## Logging (Traceability 5)

`anchor.audit_log.AuditLog` writes one JSON line per event: prediction (pseudonymous case reference, score, threshold, decision, QC codes, seed spread, input hash), clinician override, pathology outcome, and system issues. No names, dates of birth, images or free text. The case reference is an HMAC of the hospital record number with a secret that stays at the hospital. Logs stay on site; only aggregate audit reports leave.

## Periodic audit (Traceability 4)

| When | What | Tool | Trigger for action |
|---|---|---|---|
| Silent phase, monthly | Usage, decision mix, QC flags, deferral rate, score drift, overrides | `scripts/audit_report.py` | PSI of scores above 0.25 (large shift) or deferral rate far from the reference |
| Every residual-disease outcome | Miss-rate monitor (anytime-valid e-process, H0: miss rate at most 10%) | `anchor.monitor.eprocess_alarm` | Alarm: **stop clearing, recertify the threshold** (A1) |
| Quarterly | Full audit with subgroup results, calibration (intercept update), comparison with the reference, review of the risk register | audit report, `reports/y1_fairness.md` method | Change in any subgroup miss rate above the stated target with enough cases (about 60 residual cases per group for a usable bound) |
| Yearly | Re-evaluation against the evaluation plan; decision to renew, update or retire | `evaluation_plan.md` | Clinical owner and ethics committee sign-off |

## Updates and versions

A change of weights, threshold, features or QC rules is a **new version**: new git tag, new hashes of the weights, the same evaluation plan on the same reference data plus the local data, documented in the technical document, approved by the clinical owner. Old versions stay available. The threshold may be recertified locally without a new model version (A1); each recertification is logged with the patients used.

## Incidents

Any wrong-clearance, QC failure that was missed, privacy incident or software failure is logged as an issue (no patient data in the note), reviewed by the technical and clinical owners within a stated time (to be agreed), and fed back into the risk register. Fallback during any incident: standard care without the tool.

## Accountability (to be agreed in writing before any pilot)

- The treating clinician is responsible for the clinical decision; the tool only informs it.
- The hospital is responsible for the installation, data protection and monitoring.
- The developers are responsible for the model as documented, for fixing defects and for notifying the hospital of known issues.
- Liability, insurance and any compensation for patients affected by an error: to be set in the data-sharing and deployment agreement with legal advice. This project has not defined them and no deployment should start without them.
