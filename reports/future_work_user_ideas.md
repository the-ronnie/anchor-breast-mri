# Future-work ideas from Rohan (14 Oct 2026)

These are inputs to FUTURE_WORK_REVIEW.md. Rohan's guidance: "don't worry about time, we'll do all we can".

## 0. Local recertification under shift (method contribution, the most important)

- The miss-rate (FNR) guarantee is computed only among patients with residual disease, so it survives a change in pCR prevalence. It does *not* survive a change of scanner or hospital.
- **Question:** how many labelled local patients does a new hospital need to restore the guarantee?
    - Simulate on I-SPY 1 with n = 10 / 20 / 50 / 100 labelled patients.
    - Compare plain recalibration, weighted conformal (using unlabelled target scans) and per-subtype (Mondrian) calibration.
- **Why it matters:**
    - It is exactly the question a hospital like MNJ faces before adopting the model.
    - It is novel, practical and publishable, and needs only CPU.

## 1. Train for the decision, not just AUC

- Optimise directly for the number of patients cleared at a fixed miss rate.
- Use a differentiable surrogate or conformal risk training, and compare with post-hoc thresholding.
- This turns the safety layer from a wrapper into a method.

## 2. A more independent external cohort: QIN-Breast

- TCIA QIN-Breast (Vanderbilt): 3T Philips, DCE + DWI.
- The last scan is either after cycle 2 or after all treatment (before surgery). Check how many patients have a true pre-surgery scan.
- Small cohort, so possibly a stress test only.

## 3. Statistical rigour that reviewers check

- Multiple random seeds and a confidence interval on every number.
- An analysis plan fixed before the test set is seen.
- A breast-only analysis using RCB labels where available (I-SPY 1 has them).
- Report failures honestly.

## 4. Release a benchmark

- Code, post-chemo tumour-bed masks for I-SPY 2, splits and an evaluation script.
- A reusable public benchmark raises acceptance odds and citations.
