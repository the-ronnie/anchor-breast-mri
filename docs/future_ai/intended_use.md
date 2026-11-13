# Intended use, clinical setting and requirements

Covers FUTURE-AI **Universality 1** (clinical settings), **Usability 1-2** (user requirements, human oversight), **General 6-7** (ethical and societal issues, with `regulatory_ethics_societal.md`).
Status: draft for review by clinical partners. ANCHOR is a research prototype and **not for clinical use**.

## What ANCHOR is for

ANCHOR reads the pre-treatment and pre-surgery breast DCE-MRI of a patient who has had neoadjuvant chemotherapy and returns one of three answers:

| Answer | Meaning | What happens next |
|---|---|---|
| **Clear for biopsy work-up** | The score is below the clearing threshold: residual cancer is unlikely. The threshold is set so that, on average, about 10% of residual cancers are cleared by mistake. | An image-guided biopsy of the tumour bed. Surgery is **not** omitted on this answer alone. |
| **Surgery as planned** | The score is above the threshold. | Standard care. |
| **Defer** | A quality check failed (alignment, missing data, unsuitable protocol). | Standard care; the case is not scored. |

It never decides alone: a clinician reviews every case and can overrule it (`user_guide.md`).

## Intended users and setting

- **Users:** breast radiologists, breast surgeons and oncologists who decide who goes to a post-chemotherapy biopsy work-up. Not patients, not technologists.
- **Setting (first):** one tertiary cancer centre with DCE-MRI before chemotherapy and before surgery and pathology after surgery (retrospective, then a silent prospective phase; `reports/h7_mnj_protocol.md`).
- **Population:** adults with breast cancer treated with neoadjuvant chemotherapy who have a pre-treatment (T0) and a pre-surgery (T3) DCE-MRI with at least 3 phases (pre-contrast plus two post-contrast), a tumour outline at T0 (expert, or the automatic outline after a spot check), and known HR and HER2 status.
- **Not intended for:** replacing surgery or pathology; patients without both scans; non-DCE protocols; bilateral or multifocal disease beyond what was in the development data (not characterised); use as a risk score shown to patients; any population outside the target setting until locally validated.

## Settings where it was and was not tested

Developed and tested on US trial data only (I-SPY 2, I-SPY 1, Breast-MRI-NACT-Pilot). No Indian or low-resource setting data yet. Obstacles to transfer are listed in `evaluation_plan.md` (scanner vendor, DCE protocol and timing, patient mix, FTV definition, outline source). The local checks that precede use anywhere new are in `governance_monitoring_plan.md`.

## User requirements (to confirm with clinicians)

These are drafted from the project's findings and the MNJ reply; they must be confirmed by interviews with the intended users before any pilot (a gap, see `reports/future_ai_checklist.md`).

1. Show the **decision band and the reasons for any deferral**, not a probability (the raw score is not calibrated across sites: `reports/y2_uncertainty_confidence.md`).
2. Run **inside the hospital** so that images never leave it; de-identification and any data sharing follow the hospital's ethics approval.
3. Show the **tumour bed on the pre-surgery image** and the main contributing factors (indicative only; `reports/y4_explainability.md`) so the clinician can check that the right region was assessed.
4. Allow **override and logging** of the clinician's decision and, later, the pathology result (`src/anchor/audit_log.py`).
5. State the **known weak groups** next to the answer (triple-negative and HER2+ tumours, women 60+, Siemens and Philips scanners; `reports/y1_fairness.md`).
6. Work with the scans the hospital already acquires; if the late post-contrast phase differs in timing or is missing, use the no-late-phase model (`reports/y3b_robustness_fixes.md`).

## Human oversight and human factors

- Human-in-the-loop by design: every answer needs a clinician's confirmation; the tool cannot trigger or cancel treatment.
- Automation bias: the interface shows the three-band answer and the checks, never a single percentage; training material states that a "clear" answer means biopsy, not no surgery (`user_guide.md`). To be tested in a usability study (not done).
- Quality prompts for the clinician: failed alignment, bed outside the expected region, inputs outside the training range, model copies disagreeing (`src/anchor/qc.py`).

## Ethical and societal issues (summary; detail in `regulatory_ethics_societal.md`)

Wrongly clearing a patient is the main harm; it is limited by sending cleared patients to biopsy and by monitoring (`risk_register.md`). Protection is uneven across subtypes, ages and scanners, which is an equity issue that is reported openly and monitored. The tool should not reduce the role of the radiologist: it is positioned as a second reader.
