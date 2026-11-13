# Risk register

FUTURE-AI **Traceability 1** (and General 3). Likelihood and severity are judged from the evidence cited (1 low to 4 high); score = L x S. Status: **Done** = implemented and evaluated in this repository; **Planned** = specified, not yet implemented or evaluated; **Open** = no adequate mitigation yet. Owner roles are filled by the deploying institution (`governance_monitoring_plan.md`). Review: before any pilot, then every audit.

| ID | Hazard | Cause / evidence | L | S | Score | Mitigation | Status | Monitor |
|---|---|---|---|---|---|---|---|---|
| R1 | A residual cancer is wrongly cleared | Miss rate 5.2% (test), 9.8% (I-SPY 1) against a 10% target; the cancers missed look like responders | 3 | 4 | 12 | Clear means biopsy, never omission; CRC threshold; local recertification (A1); human review | Done (rule), Planned (clinical pathway) | e-process monitor on logged outcomes |
| R2 | Over-reliance on "clear" (automation bias) | Not measured; known human factor | 3 | 4 | 12 | Three-band answer, no probability, training material, override logged | Planned (usability study not done) | override rate, audit |
| R3 | New site, scanner or protocol shifts the miss rate | BPE-using models reached 22-23% on I-SPY 1; SER / washout shift +0.2 raised I-SPY 1 miss to 25.6% (Y3) | 3 | 4 | 12 | Core features only; no-late-phase model (V1); local recertification with about 30 patients; label-free mix weighting (S2 / H8) | Done (analysis), Planned (site) | e-process, PSI of scores and inputs |
| R4 | Weaker protection in subgroups | TPR 83% triple-negative, 81% age 60+, 85% Philips / Siemens (Y1) | 4 | 3 | 12 | Disclosed on leaflet and interface; stricter pooled alpha or guard tested (Y1b); subgroup monitoring | Partly done (cannot guard groups with few cases) | subgroup miss rates once enough cases |
| R5 | Registration failure places the bed wrongly | 3.6% of I-SPY 1, 1.4% of I-SPY 2 hold-out fail the check; deferral removes 2 of 8 I-SPY 1 misses (C1, Y6) | 2 | 3 | 6 | Defer on failed check (Q03); show the bed on the image for the clinician | Done | QC flag rate |
| R6 | Missing or implausible inputs | Bed missing for every patient raises the I-SPY 1 miss by 12 points (Y3); random 10% barely matters | 2 | 3 | 6 | QC defer rules; automatic outline (H1) when no outline exists | Done | QC flag rate |
| R7 | Patient outside the target population | Not tested | 2 | 3 | 6 | Population check in the user guide; QC on phases and geometry; target-population confirmation by the clinician | Partly done | audit |
| R8 | Probability misread as absolute risk | Score under-confident and not calibrated across sites (Y2, Y2c) | 3 | 2 | 6 | Show decision band; recalibrate locally before showing any probability | Done (design) | audit |
| R9 | Misleading explanation | Feature-level top-3 stable 0.69 across refits; group level 0.79 (Y4) | 2 | 2 | 4 | Group-level, indicative wording; CNN maps labelled as indicative | Done | clinician feedback (not collected) |
| R10 | Personal data exposure | Images and records are identifiable | 2 | 4 | 8 | On-site processing; de-identification before any export; pseudonymous log (HMAC); no free text | Done (design), Planned (site) | access log, data protection review |
| R11 | Performance drifts over time | Case mix, protocols and treatments change | 3 | 3 | 9 | Quarterly audit; PSI; e-process; recertify on alarm | Done (tools), Planned (schedule) | audit report (`scripts/audit_report.py`) |
| R12 | Software defect or hardware failure | Research code | 2 | 3 | 6 | Unit tests (17), logged issues, fallback = standard care when any step fails | Partly done | issue log |
| R13 | Use by someone outside the target users, or without training | Not tested | 2 | 3 | 6 | Access control by the hospital; training before use | Planned | access log |
| R14 | Tampering with weights or threshold | Not tested | 1 | 4 | 4 | sha256 hashes of weights; versioned tag; read-only deployment | Planned | hash check at start-up |
| R15 | Label definition limits (pCR includes nodes; breast MRI cannot see nodes) | Disclosed in the paper | 3 | 2 | 6 | Stated limit; local pathology reference reported with nodal status | Done (disclosure) | pathology review |
| R16 | Inequity: tool works best for groups like the training data (US, GE scanners) | Y1, E3 | 3 | 3 | 9 | Local validation before use; report subgroup results; do not deploy where unvalidated | Open (needs data from the target population) | subgroup audit |
| R17 | Deskilling or role change for radiologists | General 7 | 2 | 2 | 4 | Second-reader framing; radiologist stays the decision maker | Planned | clinician feedback |
| R18 | Regulatory non-compliance | See `regulatory_ethics_societal.md` | 2 | 3 | 6 | Research use only until classified and approved | Planned | regulatory review |

Highest residual risks that the project cannot fix by itself: R1, R2, R3 and R4 (they need a prospective, local, silent-phase evaluation) and R16 (needs data from the target population).
