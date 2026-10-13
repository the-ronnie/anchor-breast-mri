# Tier 4 pre-registration: I-SPY 1 external test

Written 13 Oct 2026, **before** any I-SPY 1 outcome or clinical file was opened. The I-SPY 1 outcome file stays in `~/anchor/data/locked/` (read-only) until step T4.2. This file is committed to git so its timestamp predates the unlock.

## Cohort

- I-SPY 1 (TCIA / IDC `ispy1`), 222 patients.
- **Eligible:** MRI1 (pre-treatment, T0) and MRI4 (pre-surgery, T3) both have a DCE series and a UCSF `VOI PE Segmentation` (FTV inside the reader's VOI).
- 121 patients meet this from the image index alone. Exclusions are logged with reasons.
- Patients whose images fail processing are excluded with the error recorded, not imputed.
- Added 13 Oct, after the pipeline run and still before unlock: patients with fewer than 3 DCE phases at T0 or T3 are excluded, because SER needs a late phase.
    - Excluded: ISPY1_1038 (T0 1 phase), ISPY1_1141 (T0 2 phases), ISPY1_1179 and ISPY1_1224 (T3 1 phase).
    - **Final external cohort: 117 patients.**
- Processed with the **frozen** I-SPY 2 pipeline (`anchor.pipeline --cohort ispy1`); the only changes are the cohort-specific loaders:
  - DCE phase grouping;
  - positive SEG masks;
  - VOI = bounding box of `VOI Breast Tissue Segmentation`;
  - MAMA-MIA expert T0 mask mapped with a y-flip (checked on 10 patients: Dice vs UCSF FTV 0.62–0.85).

## Label and covariates

- **Label:** pCR as recorded in the I-SPY 1 outcome file. Positive class = residual disease (non-pCR), as in I-SPY 2.
- **Covariates:** HR and HER2 status → the same four subtypes as I-SPY 2.
- Covariates and label are read in one step at T4.2. Age is used only if a model needs it.
- MammaPrint and treatment arm do **not** exist in I-SPY 1, so B0 clinical (I-SPY 2 version) is **not** evaluated externally. A subtype-only model is reported instead.

## Models (all trained on I-SPY 2 train only; no refitting or recalibration on I-SPY 1)

| Model | Note |
|---|---|
| B1 FTV at T3 (+ change) | Volumetric baseline |
| B2 multi-feature + subtype | Published-style model; includes the BPE proxy, which is defined differently across cohorts (known shift) |
| ANCHOR-tab | B2 + tumour-bed features |
| **ANCHOR-tab-core** | Pre-specified transportable variant: ANCHOR-tab without the BPE proxy and the bed enhancement fraction (both depend on cohort-specific breast-tissue masks) |
| B3 radiomics | From the 96³ crops |
| Deep models / final fused ANCHOR | As frozen at the Tier 3 gate (tagged commit). Final-seed weights are re-trained once with `--save-dir` and `--external` so that I-SPY 1 is scored by the same frozen recipe |

## Decision rule and endpoints

- Thresholds come from the **I-SPY 2 calibration split** (conformal risk control on residual-disease patients), never from I-SPY 1.
- **Primary:** for the final ANCHOR model at α = 10%:
  - observed FNR on I-SPY 1 with Clopper–Pearson 95% CI;
  - surgery-sparing yield (% of all, % of pCR cleared).
- **Secondary:**
  - the same at α = 5%;
  - Mondrian (per-subtype) vs plain thresholds (H4);
  - AUROC with bootstrap CI;
  - every baseline above at the same α.
- **Guarantee check:** H4 holds if the observed FNR's 95% CI includes α. A violation is reported as a finding, not fixed.

## Known shifts (stated in advance)

- I-SPY 1 DCE has 3–6 phases (I-SPY 2: 6–8), so "late" phase timing differs and SER-based features may shift.
- Site-specific FTV PE thresholds (70 / 90 / 100%).
- The breast-tissue mask differs from the I-SPY 2 background bit, so BPE proxy and bed enhancement fraction are not comparable. This is why ANCHOR-tab-core is pre-specified.
- The MAMA-MIA nnU-Net was trained on I-SPY 1 T0 scans, so its I-SPY 1 T0 output is not external; the segmentation-shift analysis on I-SPY 1 uses T3 only.
- Registration QC is lower on I-SPY 1: warped-VOI Dice median 0.60 vs 0.71.

## Not allowed after unlock

- No change to features, models, thresholds, exclusions or α.
- Any extra analysis is labelled post hoc.
