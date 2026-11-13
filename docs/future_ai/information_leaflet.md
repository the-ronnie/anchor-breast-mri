# ANCHOR information leaflet (for clinicians and care teams)

FUTURE-AI **Traceability 2 (i)**. Plain-language summary of what the tool does, what it does not do, and how to use it. Research prototype; not for clinical use.

## What ANCHOR does

After chemotherapy, many patients have no cancer left, but surgery is still the only way to know. ANCHOR compares the MRI from before chemotherapy with the MRI from before surgery, looks at the place where the tumour was (the *tumour bed*) and gives one of three answers: **clear for biopsy work-up**, **surgery as planned**, or **defer**.

## What the answers mean

- **Clear for biopsy work-up.** Residual cancer is unlikely. In our tests, about 1 in 4 to 1 in 3 patients cleared this way still had some cancer, so **the next step is a biopsy of the tumour bed, not omitting surgery.**
- **Surgery as planned.** The usual pathway. A patient in this group can still have no cancer left: 68% of patients with no cancer left were not cleared on I-SPY 2 and 40% on I-SPY 1.
- **Defer.** A check failed (for example the scans could not be aligned). Nothing was concluded.

## How well it works (research data, US trials)

| Measure | I-SPY 2 held-out (175 patients) | I-SPY 1 (112 patients) |
|---|---|---|
| Residual cancers wrongly cleared | 6 of 115 (5.2%, 95% CI 1.9 to 11.0) | 8 of 82 (9.8%, 4.3 to 18.3) |
| Patients with no cancer left who were cleared | 19 of 60 (32%) | 18 of 30 (60%) |
| Of patients cleared, share with no cancer left (NPV) | 0.76 | 0.69 |

The wrong-clearance rate is set by a threshold with a target of 10% on average; it is checked on separate patients, not guaranteed for an individual patient or a new hospital. Details: `reports/y5_sens_spec.md`.

## Known limits and who is less well protected

- **Weaker protection** (more cancers wrongly cleared) in triple-negative and HER2-positive tumours, in women aged 60 and over, and on Siemens and Philips scanners than on GE scanners. Numbers and caveats: `reports/y1_fairness.md`. Groups that were too small to judge: Asian patients, individual treatment arms, HR-/HER2+ tumours.
- Tested only on US trial data. Not yet tested in India or on other protocols.
- It cannot see lymph-node disease; "no cancer left" in the trial labels includes the nodes.
- The score is not a risk estimate and does not predict survival.
- It can be wrong in ways it cannot flag: the cancers it wrongly clears tend to *look like* complete responders (small, faint residual enhancement).

## Checks built in

Alignment of the two scans; missing or impossible inputs; unsuitable protocol; values outside the range seen in development; disagreement between the model copies (shown as a note). Any failed check defers the case. A miss-rate monitor and a drift check run on the hospital's own results (`governance_monitoring_plan.md`).

## What to do

1. Check the tumour bed outline on the pre-surgery image. If it is on the wrong place, ignore the answer and report it.
2. Treat "clear" as "offer a biopsy work-up". Follow your institution's protocol.
3. Record your decision and, later, the pathology result in the log so that the tool can be monitored.
4. Report anything unexpected to the technical owner (`governance_monitoring_plan.md`).

Version: ANCHOR frozen model (git tag `tier3-freeze`), threshold 0.4764. Contact: the project team and the hospital's clinical owner.
