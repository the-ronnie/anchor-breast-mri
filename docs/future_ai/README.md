# FUTURE-AI documents

Documents the FUTURE-AI guideline (Lekadir et al., BMJ 2025) asks a project to have before it can claim to follow it. The mapping to the 30 recommendations, with an honest status for each and the roadmap, is in [../../reports/future_ai_checklist.md](../../reports/future_ai_checklist.md).

| Document | FUTURE-AI recommendations |
|---|---|
| [intended_use.md](intended_use.md) | Universality 1; Usability 1-2; General 6-7 |
| [information_leaflet.md](information_leaflet.md) | Traceability 2 (information leaflet) |
| [technical_document.md](technical_document.md) | Traceability 2 (technical document / model card) |
| [risk_register.md](risk_register.md) | Traceability 1; General 3 |
| [governance_monitoring_plan.md](governance_monitoring_plan.md) | Traceability 3-6; Usability 2 |
| [evaluation_plan.md](evaluation_plan.md) | General 4; Fairness 1-2; Robustness 1; Universality 3-4 |
| [regulatory_ethics_societal.md](regulatory_ethics_societal.md) | General 2, 5, 6, 7 |
| [user_guide.md](user_guide.md) | Usability 3 |
| [stakeholder_log.md](stakeholder_log.md) | General 1 |

Code added for these: `src/anchor/qc.py`, `audit_log.py`, `monitor.py`, `explain.py`; `scripts/audit_report.py`, `build_qc_ranges.py`, `y_common.py`, `y1_*` to `y6_*`; tests in `tests/test_deploy.py` and `tests/test_explain.py`. Status: research prototype, not for clinical use; the documents are drafts to be reviewed with clinicians.
