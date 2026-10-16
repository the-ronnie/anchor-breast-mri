# E2 pre-registration: Breast-MRI-NACT-Pilot as a second external test

Written 16 Oct 2026, before any NACT-Pilot outcome was computed. (The clinical sheet's column names were read to define the label; no pCR rate, score or FNR has been looked at.)

## Cohort

- TCIA / IDC `breast_mri_nact_pilot` (UCSF, 64 patients, 2–4 MRI visits). Same series layout as I-SPY 1 (3-phase sagittal DCE, UCSF PE1 / SER maps, `VOI PE Segmentation thresh=70`, breast-tissue masks).
- **T0** = first MRI visit; **T3** = last MRI visit with a DCE and a VOI FTV segmentation (the pre-surgery scan). Patients without a second visit are excluded.
- Processed with the frozen pipeline (`anchor.pipeline --cohort nact`, I-SPY 1 loaders; MAMA-MIA expert T0 mask mapped with the I-SPY 1 y-flip, checked on 3 patients: Dice vs UCSF FTV 0.66–0.85). Pipeline checked on 3 patients: our FTV equals the sheet's volumes (9.02 vs 9.03, 0.34 vs 0.34, 0.83 vs 0.83 mL).
- Same ≥ 3-phase rule as I-SPY 1. Processing failures are excluded with the error recorded.

## Label and covariates

- **pCR** = no residual invasive tumour at pathology (`path size (cm)` = 0) **and** no positive nodes (`LN` = 0). Residual disease otherwise. Patients with either field missing are excluded. (The sheet has no pCR column; this matches ypT0 ypN0 except that in-situ residue cannot be told apart.)
- **Subtype** from `ER positive`, `PR Positive`, `HER2 Positive` (HR+ = ER or PR positive). Every model evaluated uses subtype, so patients with missing receptor status are **excluded**.
- MammaPrint / arm do not exist; B0 is not evaluated.

## Models and decision rule (unchanged, no refitting or recalibration)

- Tabular models refit on I-SPY 2 train exactly as in `scripts/evaluate_external.py`: B1, B2, ANCHOR-tab, **ANCHOR-tab-core**, B3 if radiomics are available.
- Deep / fused ANCHOR: scored with the frozen weights on Ada (when GPUs are free); the fused stacker is the frozen one.
- Thresholds: CRC on the I-SPY 2 calibration split, α = 10% (primary) and 5%; plain and Mondrian.

## Endpoints

- **Primary:** observed FNR at α = 10% with Clopper–Pearson 95% CI for ANCHOR-tab-core (available first) and ANCHOR (fused) (when deep scores exist). The guarantee "holds" if the CI includes α or lies below it.
- **Secondary:** % of pCR patients cleared (expected to be imprecise: few pCR patients), AUROC, the same for every baseline, the C1 registration-QC deferral rule.
- **Known limitation stated in advance:** NACT-Pilot has few pCR patients and is from UCSF (same group as I-SPY 1 / I-SPY 2 image analysis), so it is a stress test of the miss-rate guarantee, not of yield, and not a fully independent site.

## Not allowed after unlock

No change to features, models, thresholds, exclusions, label definition or α; anything extra is labelled post hoc.
