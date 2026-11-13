# ANCHOR user guide (training material, first version)

FUTURE-AI **Usability 3**. One page for the intended users. Research prototype; to be tested with users and revised before any pilot.

## Before you start
- The patient had neoadjuvant chemotherapy and has a pre-treatment and a pre-surgery DCE-MRI with at least 3 phases.
- The pre-treatment tumour outline is available (expert, or the automatic outline; check the first cases).
- HR and HER2 status are known.

## Reading the result
1. Look at the **answer band** first: *Clear for biopsy work-up*, *Surgery as planned* or *Defer*.
2. Open the **pre-surgery image with the tumour bed**. If the bed is not where the tumour was, ignore the answer and report it.
3. Read the **checks**: alignment, inputs inside the usual range, model copies agree. A failed check turns the answer into *Defer*.
4. Read the **main contributors** (groups such as residual enhancement in the bed, size, change with chemotherapy). They are indicative, not the reason for the answer.

## What "clear" means
It means offer a biopsy work-up. About 1 in 4 to 1 in 3 cleared patients still had some cancer. Do not omit surgery on this answer.

## Where it is weaker
Triple-negative and HER2+ tumours, women 60 and over, Siemens and Philips scanners. Not tested outside US trial data. It cannot see lymph nodes.

## Your decision
You decide. Record it (override or confirm) and, later, the pathology result. Report anything strange to the technical owner.

## Do not
Show the answer to the patient as a risk figure; use it on patients outside the target group; use it when the bed outline is wrong or a check has failed.
