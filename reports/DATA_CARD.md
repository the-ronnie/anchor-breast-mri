# Data card: I-SPY 2 development cohort (v1.1, 16 Oct 2026; cohort frozen 12 Oct 2026)

![Cohort flow](fig_consort.png)

Figure: `scripts/fig_consort.py`.

## Sources

| Item | Source |
|---|---|
| Clinical labels | TCIA `ISPY2-Imaging-Cohort-1-Clinical-Data.xlsx` (sheet `ISPY2_n985_TCIA_clinical`) |
| Columns | `Patient_ID, Arm, HR, HER2, MP (MammaPrint), pCR, Age_at_Screening, Race, menopausal_status, ethnicity` |
| Published MRI features | TCIA `Multi-feature-MRI-NACT-Data.xlsx` (384 patients, Li et al. 2020): FTV per visit (`VOLUME_TUM_BLU_V10..V40`), sphericity, longest diameter, BPE, and % changes |
| Images | IDC collections `ispy2` (719 patients) and `acrin_6698` (266 of its 385 patients are in Imaging Cohort 1; the other 119 have no clinical row) |
| Patient ID link | IDC `PatientID` numeric suffix (`ISPY2-123456`, `ACRIN-6698-123456`) = clinical `Patient_ID`. The two collections share no patients |

## Label

`pCR` = 1 if no residual invasive cancer in breast and axillary nodes (ypT0/is ypN0, the I-SPY 2 trial definition). The project's positive class is **y = 1 − pCR (residual disease)**. pCR is non-missing for all 985 patients. **[confirm wording in the TCIA data dictionary, runbook C5]**

## Cohort flow

| Step | Patients |
|---|---|
| Imaging Cohort 1 clinical sheet | 985 |
| Found in IDC (`ispy2` 719 + `acrin_6698` 266) | 985 |
| With a T3 (pre-surgery) study | 870 |
| **With VOLSER analysis masks at both T0 and T3, pCR known → eligible** | **865** |

## Mid-treatment visits (v1.1, for the four-visit extension)

Counted on 16 Oct 2026 from the IDC index (VOLSER `original DCE` + `Analysis Mask` per visit) for the 865 eligible patients:

| Visit | Patients | DCE + mask size |
|---|---|---|
| T0 (pre-treatment) | 865 | 114 GB |
| T1 (≈ 3 weeks) | 850 | 112 GB |
| T2 (≈ 12 weeks, between regimens) | 826 | 109 GB |
| T3 (pre-surgery) | 865 | 113 GB |
| All four visits | **815** | |

UCSF PE2 / SER maps (≈ 30 GB per visit) are not needed: PE / SER are recomputed from the DCE phases, as in the frozen pipeline. About 84% of series are uni-lateral crops at every visit.

## Eligible cohort by subtype

| Subtype | n | pCR rate |
|---|---|---|
| HR+/HER2− | 340 | 17.4% |
| HR+/HER2+ | 139 | 37.4% |
| HR−/HER2+ | 73 | 67.1% |
| Triple-negative | 313 | 42.8% |
| All | 865 | ≈ 34% |

## Split v1

`splits/ispy2_split_v1.csv`, seed 2026, stratified by subtype × pCR. Five CV folds inside train.

| Split | n | Residual disease | pCR rate |
|---|---|---|---|
| train | 517 | 342 | 33.8% |
| cal | 173 | 114 | 34.1% |
| test | 175 | 115 | 34.3% |

The calibration split has 114 residual-disease patients. That is enough for conformal risk control (needs ≥ 19 at α = 5%) and for the high-probability version (needs ≥ 59 at α = δ = 0.05).

Per-subtype calibration strata are small for HR−/HER2+ (15 patients) and HR+/HER2+ (27 patients). Mondrian calibration therefore falls back to the pooled threshold for strata with fewer than 40 positives.

## External cohorts (labels locked until Tier 4)

| Cohort | Status |
|---|---|
| I-SPY 1 (`ispy1`, 222 patients; 188 with all 4 visits) | Each visit has raw DCE, PE1/SER maps and a `PE Segmentation thresh=70` SEG. Visits are ordered by `StudyDate` (dates shifted to the 1980s). Outcome file stored read-only in `~/anchor/data/locked/` on Ada, **not opened** |
| Breast-MRI-NACT-Pilot (64 patients) | Outcome file `SharedClinicalAndRFS.xls` stored in the same locked folder |

## Early sanity check (published features, 384 patients, unadjusted)

| Feature (% change T0 → T3 unless noted) | AUC for pCR |
|---|---|
| Longest diameter | 0.74 |
| FTV T0 → T2 | 0.71 |
| FTV T0 → T3 | 0.64 |
| FTV at T3 | 0.63 |
| BPE | 0.57 |

These are lower than the published ~0.76–0.81. Expected reasons:

- the published models are multi-feature and subtype-specific;
- percent change floors at −100%, which creates heavy ties.

This is the first thing to resolve at the Tier 1 gate (B1/B2).

## Derived features (pipeline `anchor.pipeline`, feature version 2)

- **Analysis mask:** FRACTIONAL inverse bit mask.
    - FTV = value 0; VOI = bit 32 clear; OMIT = bit 64; background = bit 8.
    - Our FTV reproduces the published `VOLUME_TUM_BLU_V10` / `V40` exactly.
- **PE / SER:** computed from DCE phases.
    - PE = 100·(phase1 − pre)/pre, with a dark-voxel floor.
    - SER = (phase1 − pre)/(last − pre).
    - UCSF PE2 / SER maps are kept as `*_ucsf` features, because PE2 scaling is inconsistent across scanners.
- **Shape:** FTV volume, Feret diameter (all voxels and largest component), sphericity, number of components.
- **BPE proxy:** PE of non-background tissue more than 10 mm outside the VOI. Not comparable to the published `BPE_5slice_mean`.
- **Expert T0 mask (MAMA-MIA):** stored on the VOLSER voxel grid with different header geometry. Mapped in index space: flip x / y where the axis signs disagree, never z.
- **Tumour bed:** expert mask warped T0 → T3 (ANTs SyNRA on the early phase), dilated 5 mm. QC metrics:
    - `reg_qc_voi_dice` (warped T0 VOI vs T3 VOI);
    - `T3_ftv_frac_inside_bed`;
    - `bed_overlap_t3voi`.
- **nnU-Net (MAMA-MIA, held-out fold per patient):** run at T0 and T3 on the first post-contrast phase, z-scored over all phases, at 1 mm.
- **Crops (`crops/<pid>.npz`):** 96³ at 1 mm in T3 space, around the bed centroid.
    - Images: `t0_pre / t0_early / t0_late` (warped) and `t3_pre / t3_early / t3_late`.
    - Masks: `bed`, `bed_identity`, `ftv_t3`, `voi_t3`, `ftv_t0w`, `nn_t3`.
