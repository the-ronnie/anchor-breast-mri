# Pre-flight checks and baseline runbook

> **Status (12 Oct 2026):** Tier 0 is complete (GO). Live status and next commands are in [STATUS.md](../../STATUS.md) and [CHECKLIST.md](../CHECKLIST.md). Cluster specifics that changed after this runbook was written (partitions, CPU accounting, storage) are in [ADA_SETUP.md](../../ADA_SETUP.md). The baseline recipes below still apply. B6 is now extension X2; radiomics uses `anchor.features.radiomics_lite` instead of PyRadiomics.

Companion to the final proposal, *When Can Surgery Be Safely Avoided?*
([Claude Doc](https://claude.ai/code/artifact/865ff753-5568-4a1a-b51e-65163dfe6a21)).
The proposal says **what** we will do and why. This file says **how to start**:

- the checks to run before any modelling, so nothing surprises us in later tiers;
- the exact recipe for baselines B0–B6.

Owners: **E** = Ekansh (imaging), **R** = Rohan (modelling). Work is organised by tier, as in [PROJECT_PLAN.md](../PROJECT_PLAN.md). This file covers Tier 0 (checks) and the baseline recipes used in Tiers 1–3.

---

## 0. Already verified (11 Oct 2026, live query of the IDC index, `idc-index` 0.13.0)

| Collection (IDC id) | Patients | Studies | Total size | Notes |
|---|---|---|---|---|
| `ispy2` | 719 | 2,688 | 1,705 GB | Study descriptions are `ISPY2_MRI_T0`…`T3`. Counts: T0 717, T1 690, T2 647, **T3 634** |
| `acrin_6698` | 385 | 1,123 | 822 GB | Study descriptions are `ACRIN-6698_ISPY2_MRI_T0`…`T3`. **T3 only 237**. Has DWI tumour SEGs |
| `ispy1` | 222 | 847 | 76.5 GB | Free-text study descriptions, so visits must be ordered by `StudyDate`. Has SEG masks: `PE Segmentation thresh=70`, breast tissue. Only ~90 PE/SER map series, so **recompute PE/SER from raw phases** |
| `breast_mri_nact_pilot` | 64 | 189 | 19.8 GB | Optional second external test |
| `qin_breast` | 68 | 216 | 11.2 GB | Optional |
| `duke_breast_cancer_mri` | 922 | 922 | 368.5 GB | Pre-treatment only; out of scope |

**Derived I-SPY 2 "VOLSER" series.** These are the ones we want. Each comes in a uni-lateral cropped variant (most visits) or a bi-lateral variant (~590 visits).

| Series description | Modality | Avg size |
|---|---|---|
| `ISPY2: VOLSER: uni-lateral cropped: original DCE` | MR | 96.5 MB |
| `ISPY2: VOLSER: uni-lateral cropped: PE2` (also PE5 / PE6) | MR | 14 MB |
| `ISPY2: VOLSER: uni-lateral cropped: SER` | MR | 14 MB |
| `ISPY2: VOLSER: uni-lateral cropped: Analysis Mask` | SEG | 6.7 MB |

**Size check.** These four series across *all* visits of `ispy2` + `acrin_6698` total **≈ 400 GB** (3,163 studies). T0 + T3 only is **≈ 200 GB**. Masks are present at all 4 visits for 595 of 719 I-SPY 2 patients.

**Open from this check.** The ACRIN-6698 ∩ ISPY2 patient overlap is not yet computed. The proposal's 985 = 719 + 266 implies an overlap of 119. Verify this in B6 below.

---

## 1. Pre-flight checks (Tier 0)

Each check has a **pass** criterion and a **fallback if it fails**. Do these before writing model code.

### A. Infrastructure on Ada — owner E + R, first

Ada facts, storage plan, environment pins and job templates are in [ADA_SETUP.md](../../ADA_SETUP.md). Each student uses their **own** Ada account; sharing is prohibited.

| ID | Check | How | Pass | If it fails |
|---|---|---|---|---|
| A1 | GPU access and driver | `sacctmgr show assoc user=$USER format=Account,QOS`; short `srun -p u22 --exclude=gnode022`, then `nvidia-smi` | **Done 12 Oct:** `research`/`medium`; RTX 2080 Ti 11 GB; driver 570 / CUDA 12.8 | — |
| A2 | Storage quota | `quota -s`; `df -h ~ /share1/$USER /scratch /ssd_scratch` | **Done 12 Oct:** `/home2` 50 GB (23 GB free), `/share1` 100 GB (87 GB free), node `/scratch` ≈ 1.3 TB free | Raw DICOM never stored long-term: batch download → convert → tar to `/share1` → delete (ADA_SETUP §4) |
| A3 | Internet from compute vs login node | `curl -sI https://s3.amazonaws.com` on the login node and inside `srun` | **Done 12 Oct:** login and compute nodes both reach S3 | Login node only: download in ≤ 80 GB batches to `/share1`, convert in jobs; or download on campus LAN machine and `rsync` |
| A4 | Job limits | Verified: `medium` = 40 CPUs, 4 GPUs, 125 GB, 20 jobs, 4-day wall; `u22` default time 1 h; ≤ 3 GB RAM/CPU | **Done 12 Oct:** 1-GPU job started within seconds | Checkpoint every epoch; use 1080 Ti nodes for inference-only jobs |
| A5 | Environment | venv/conda in `$HOME` (≤ 10 GB; home has 23 GB free) with current `torch` (cu126 wheel; glibc 2.34, driver 570), `monai`, `nnunetv2`, `antspyx`, `pyradiomics`, `SimpleITK`, `dcm2niix`, `highdicom`, `idc-index`, `scikit-learn`, `statsmodels`, `mapie` | `torch.cuda.is_available()` is `True` on a GPU node; every import works | Singularity (`u22/singularity-ce/4.2.2`) with a modern image |
| A6 | Course logistics | Confirm mid-term date, report format, Ada allocation; tell MNJ the project is selected, as the partner asked; ask MNJ which reference the broken DOI meant | Dates known | Keep our internal tier gates |

### B. Data access — owner E (B1–B2, B5–B6), R (B3–B4)

| ID | Check | How | Pass | If it fails |
|---|---|---|---|---|
| B1 | Reproduce the inventory | Run the query in §4.1 | Counts match §0 | Index changed; re-plan sizes |
| B2 | 20-patient pilot download | §4.2, T0 + T3 VOLSER series for 20 random I-SPY 2 patients; time it | ≈ 5 GB in < 1 h; extrapolate full time | Use the NBIA Data Retriever with a filtered manifest |
| B3 | Clinical labels | Download the I-SPY 2 clinical spreadsheet from the [TCIA collection page](https://doi.org/10.7937/TCIA.D8Z0-9T85). Parse pCR, HR, HER2, arm | pCR non-missing for ≥ 900 of 985; pCR rate ≈ 32% | Check the ACRIN-6698 sheet; drop unlabeled patients |
| B4 | MAMA-MIA access and linkage | Synapse account + token; download `segmentations/expert` and the clinical file; map MAMA-MIA case IDs to TCIA `PatientID` for 20 pilot patients | ≥ 95% of I-SPY 2 patients map to an expert T0 mask | Use UCSF T0 analysis masks as the bed prior instead |
| B5 | I-SPY 1 pilot | Download 5 patients; order visits by `StudyDate`; find raw DCE phases and the `PE Segmentation thresh=70` SEG | 4 visits identifiable; phases readable | Use the TCIA I-SPY 1 clinical sheet's visit mapping |
| B6 | Cohort overlap | Intersect `PatientID` of `ispy2` and `acrin_6698` | Overlap ≈ 119; union ≈ 985 | Treat the collections as separate; deduplicate by PatientID |

### C. Data integrity — owner E

| ID | Check | How | Pass | If it fails |
|---|---|---|---|---|
| C1 | DICOM → NIfTI | `dcm2niix` on the cropped original DCE; check phase count, spacing, orientation, intensity range | Same number of phases at T0 and T3 per patient; spacing ≤ 1.5 mm in-plane | Handle per-vendor quirks; resample to a fixed grid |
| C2 | Decode the Analysis Mask SEG | `highdicom.seg.segread`; list segment labels; document what each segment means (VOI, exclusions) | FTV computed as voxels in the VOI with PE ≥ 70% matches the spreadsheet FTV within ±5% on 10 patients | Use the spreadsheet FTV for B1; flag the discrepancy |
| C3 | Uni- vs bi-lateral variants | Count each per visit; write one loader that handles both | Every patient has exactly one usable variant per visit | Prefer uni-lateral; crop bi-lateral to the lesion side |
| C4 | Cohort flow (CONSORT) | Table: patients → with T0 → with T3 → with pCR → with MAMA-MIA mask | Final N ≥ 800 for I-SPY 2 | If < 600, merge T2 as a fallback "late" scan and say so |
| C5 | Label definition | Read the data dictionary: is `pCR` ypT0/is ypN0? Is RCB available? | Definition documented in the data card | Ask on the TCIA forum; state the assumption |
| C6 | Visual QC | Simple viewer (napari or matplotlib grid) of T0/T3 + mask for 20 patients, 5 per subtype | No flipped sides, empty masks only where the reader drew the prior bed | Exclude broken cases; log them |

### D. Method smoke tests (each ≤ ½ day)

| ID | Check | Owner | How | Pass | If it fails |
|---|---|---|---|---|---|
| D1 | MAMA-MIA nnU-Net runs | E | Read the [README](https://github.com/LidiaGarrucho/MAMA-MIA) preprocessing (which phase or subtraction it expects; full image vs crop). Infer 5 T0 + 5 T3 volumes | Plausible masks; ≤ 60 s/volume on the GPU | Use UCSF masks; drop N3 to a smaller subset |
| D2 | Registration | E | ANTsPy rigid→affine→SyN T0 pre-contrast → T3 pre-contrast on 5 patients; also try the [Han et al. code](https://github.com/fiy2W/Treatment-aware-Longitudinal-Registration) | Breast-outline overlap ≥ 0.85; warped T0 mask lies inside the T3 VOI | Affine-only; or skip registration and use the UCSF T3 VOI as the bed |
| D3 | Deep model fits in memory | E | 3D ResNet-18, 3 channels, 96³ crop, mixed precision, 1 epoch on 20 crops | Batch ≥ 4 fits; epoch time measured → extrapolate | 64³ crops, batch 2, gradient accumulation |
| D4 | Conformal risk control is correct | R | Implement the threshold rule from the proposal; simulate 1,000 calibration/test draws on synthetic scores (n₁ = 130) | Mean test FNR ≤ α for α = 0.05, 0.10 | Fix the implementation before touching real data |
| D5 | Statistics utilities | R | Bootstrap CI (2,000 patient-level resamples), DeLong, Clopper–Pearson; check against `scikit-learn` / `statsmodels` / a published example | Matches reference to 3 decimals | Use an existing package |
| D6 | Prediction file format | R | Every model writes `preds/<model>.csv` with `patient_id, split, fold, y, score, subtype` | The conformal layer and metrics read any model's file | Fix the writer |

### E. Leakage and splits — owner R, before Tier 1 modelling

| ID | Check | Pass |
|---|---|---|
| E1 | Freeze `splits/ispy2_split_v1.csv` (patient_id, split ∈ {train, cal, test}, cv_fold, seed) | Committed to git **before** any model is trained; stratified by subtype × pCR |
| E2 | MAMA-MIA nnU-Net fold assignment | Know which fold model did *not* see each I-SPY 2 / I-SPY 1 patient; use it for out-of-fold T0 Dice |
| E3 | Lock I-SPY 1 labels | Labels live in a separate file opened only in Tier 4 |
| E4 | No test peeking | Test-split metrics are computed by one script, run at gates only |

### Tier 0 exit gate (go / no-go)

Proceed to baselines only if all of the following hold. Otherwise apply the listed fallbacks and re-plan before starting Tier 1.

- A1–A5 pass
- B2–B4 pass
- C4 gives N ≥ 600
- D4 passes

---

## 2. Baseline runbook (Tiers 1–3)

**Common protocol for every model.**

- **Splits:** train on `train` with 5-fold CV for model selection. Report on `test`. Never use `cal` for training: it is reserved for the conformal threshold.
- **Positive class:** residual disease (non-pCR).
- **Outputs:**
    - `preds/<id>.csv` (format D6), with out-of-fold scores for train and scores for cal / test;
    - a metrics JSON: AUROC + bootstrap CI, AUPRC, Brier, and yield / observed FNR at α = 0.10 and 0.05 after the conformal layer.
- **Logging:** one row per run in `runs.csv` (model, config hash, seed, metrics) or MLflow.

| ID | Owner, tier | Features | Model | Notes | Literature reference point |
|---|---|---|---|---|---|
| **B0** Clinical | R, T1 | HR, HER2 (4 subtypes one-hot), age, treatment arm if available | L2 logistic regression | Floor; also used inside every later model | Clinical variables are often the strongest single signal |
| **B1** FTV | R, T1 | T3 FTV; % ΔFTV (T0→T3); from the spreadsheet or computed in C2 | Threshold on % ΔFTV; then logistic | Reproduce published values first (Tier 1 gate) | I-SPY 2 FTV 0.76 post-NAC ([Li 2019](https://doi.org/10.1002/jmri.26770)); I-SPY 1 volume 0.70 ([Hylton 2012](https://doi.org/10.1148/radiol.12110748)) |
| **B2** Multi-feature | R, T1 | FTV, longest diameter, sphericity, BPE at T0 and T3 + Δ + subtype | L2 logistic regression | Our version of the published I-SPY 2 model | 0.81 ([Li 2020](https://doi.org/10.1038/s41523-020-00203-7)) |
| **B3** Radiomics | E features, R model, T1 | PyRadiomics first-order + GLCM/GLRLM/GLSZM on PE-early and SER maps inside the tumour bed, T0 / T3 / Δ; fixed bin width; resample to 1 mm | LASSO logistic and gradient boosting; feature selection inside folds | Save the pyradiomics YAML with the results | 0.83 ([Sutton 2020](https://doi.org/10.1186/s13058-020-01291-w)) |
| **B4** Original pitch | E masks, R model, T2 | MAMA-MIA nnU-Net mask predicted **on T3** → volume, SER, diameter + clinical | Gradient boosting | Tests segmentation-first; reuses N3 inference | ≈ volume ([LIMA 2025](https://doi.org/10.1007/s00330-025-11801-z)) |
| **B5** Deep T3-only | E, T3 | 96³ crop centred on the T3 VOI; channels pre / early / late post-contrast | 3D ResNet-18, MedicalNet init; flips, small rotations, intensity jitter; class-balanced loss | 5 folds × 1 seed for selection, 5 seeds for the final model | 0.74 ([Kim 2024](https://doi.org/10.1038/s41598-024-74276-w)) |
| **B6** Frozen encoder | E, T3 | T0 + T3 crops through MST (DINOv2 slice encoder) or Pillar-0; mean-pool slice embeddings | Logistic regression on embeddings + subtype | Cheap; no fine-tuning | 0.736 ([arXiv 2608.09991](https://arxiv.org/abs/2608.09991)) |

**ANCHOR (P)** is built on top of these in Tier 3: B2 features + B3-Δ + Siamese T0/T3 deep score with the bed-prior channel, then late fusion and the conformal layer. See proposal §Method.

**Segmentation-shift study (N3)** runs alongside B4 in Tier 2. Run nnU-Net on all four I-SPY 2 visits and compare with the UCSF analysis masks. Report lesion detection rate, false-positive volume and volume error by visit × response × subtype. Report Dice only where the reference is non-empty.

---

## 3. Suggested repo layout

```text
anchor/
  configs/            # yaml per experiment
  data/               # NOT in git: dicom/, nifti/, masks/, clinical/
  splits/             # ispy2_split_v1.csv (in git, frozen)
  src/
    io/               # idc download, dcm2niix wrappers, SEG decoding, loaders
    features/         # ftv.py, kinetic.py, radiomics.py
    registration/     # ants_reg.py, han_reg.py
    models/           # tabular.py, resnet3d.py, siamese.py, frozen_encoder.py
    conformal/        # crc.py (+ tests with synthetic data)
    eval/             # metrics.py, bootstrap.py, delong.py, decision_curve.py
  preds/              # per-model prediction CSVs
  reports/            # figures, tables, CONSORT
  PREFLIGHT_AND_BASELINES.md
```

---

## 4. Snippets

### 4.1 Inventory (B1)

```python
from idc_index import IDCClient
c = IDCClient()
print(c.sql_query("""
SELECT collection_id, StudyDescription, COUNT(DISTINCT StudyInstanceUID) studies
FROM index WHERE collection_id IN ('ispy2','acrin_6698')
GROUP BY 1,2 ORDER BY 1,2"""))
```

### 4.2 Pilot download of T0 + T3 VOLSER series (B2)

```python
from idc_index import IDCClient
c = IDCClient()
sel = c.sql_query("""
SELECT SeriesInstanceUID, PatientID, StudyDescription, SeriesDescription, series_size_MB
FROM index
WHERE collection_id = 'ispy2'
  AND StudyDescription IN ('ISPY2_MRI_T0','ISPY2_MRI_T3')
  AND SeriesDescription LIKE 'ISPY2: VOLSER:%'
  AND (SeriesDescription LIKE '%original DCE' OR SeriesDescription LIKE '%Analysis Mask'
       OR SeriesDescription LIKE '%: SER' OR SeriesDescription LIKE '%: PE2')
""")
pilot = sel[sel.PatientID.isin(sel.PatientID.drop_duplicates().sample(20, random_state=0))]
print(len(pilot), "series,", round(pilot.series_size_MB.sum()/1024, 1), "GB")
c.download_from_selection(seriesInstanceUID=list(pilot.SeriesInstanceUID),
                          downloadDir="data/dicom/ispy2_pilot",
                          dirTemplate="%PatientID/%StudyDescription/%SeriesDescription")
```

Check the exact `download_from_selection` / `dirTemplate` arguments against `help(c.download_from_selection)` for your installed version.

### 4.3 Conformal threshold (D4)

```python
import numpy as np

def crc_threshold(scores_pos, alpha):
    """scores_pos: calibrated P(residual) for residual-disease patients in the cal split.
    Clear a patient when score < lambda. Returns the largest lambda with
    (n1*FNR_hat(lambda) + 1)/(n1 + 1) <= alpha (conformal risk control)."""
    s = np.sort(np.asarray(scores_pos))
    n1 = len(s)
    k = int(np.floor(alpha * (n1 + 1) - 1))   # max positives allowed below lambda
    if k < 0:
        return 0.0                              # cannot clear anyone (n1 too small)
    return s[k] if k < n1 else 1.0              # lambda = (k+1)-th smallest positive score

# synthetic sanity check: mean test FNR should be <= alpha
rng = np.random.default_rng(0)
fnrs = []
for _ in range(1000):
    cal = rng.beta(5, 2, 130)                   # positives' scores
    test = rng.beta(5, 2, 130)
    lam = crc_threshold(cal, 0.10)
    fnrs.append(np.mean(test < lam))
print(np.mean(fnrs))                            # expect <= 0.10
```

---

## 5. Open questions to settle in Tier 0

- [ ] Ada: GPU model, memory, storage quota, internet on compute nodes, walltime (A1–A4)
- [ ] Course: mid-term date and report format; does it line up with our Tier 2 gate (mid-term write-up)?
- [ ] MNJ: confirm selection, ask about the broken DOI (10.4238/n53tzp26), ethics timeline for ~100 cases
- [ ] Does the I-SPY 2 spreadsheet include FTV per visit, RCB, and breast-only ypT? (C2, C5)
- [ ] Which MAMA-MIA nnU-Net fold saw which patient? (E2)
