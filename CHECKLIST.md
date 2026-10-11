# ANCHOR project checklist

Live status of [PROJECT_PLAN.md](PROJECT_PLAN.md). Recipes are in [PREFLIGHT_AND_BASELINES.md](PREFLIGHT_AND_BASELINES.md); cluster details in [ADA_SETUP.md](ADA_SETUP.md).
Owners: **E** = Ekansh, **R** = Rohan. Last updated: 12 Oct 2026.

## Tier 0: Pre-flight checks. **GO (12 Oct 2026)**

**Ada infrastructure**

- [x] A1 Account `research` / QoS `medium`; RTX 2080 Ti 11 GB; driver 570 / CUDA 12.8
- [x] A2 Storage: home 50 GB (23 GB free), `/share1` 100 GB (87 GB free), node scratch ≈ 1.3 TB
- [x] A3 Login and compute nodes reach AWS S3 (IDC downloads)
- [x] A4 Job limits: 40 CPUs, 4 GPUs, 125 GB, 4-day wall; partitions `u22` / `u22-cpu`; always exclude gnode022
- [x] A5 Env `~/envs/anchor` (Python 3.12): torch 2.14 cu126 (GPU verified), MONAI, nnU-Net v2, ANTsPy, SimpleITK, highdicom, idc-index, sklearn, statsmodels, MAPIE. PyRadiomics deferred to Tier 1 (no cp312 wheel). Env Python only works on compute nodes
- [ ] A6 Course dates and report format; tell MNJ the project is selected; ask MNJ about the broken DOI. **Rohan / Ekansh**

**Data access**

- [x] B1 IDC inventory (I-SPY 2: T0 717 / T3 634 studies; derived T0 + T3 series ≈ 200 GB)
- [x] B2 Pilot: 20 patients / 159 series / 6.1 GB in 14.5 min (7.2 MB/s) → full T0 + T3 ≈ 265 GB, ≈ 10.5 h single-stream
- [x] B3 Clinical labels: 985 patients, pCR complete, 32.2% pCR
- [x] B4 MAMA-MIA linkage: **864 / 865 eligible patients (99.9%)** have an expert T0 mask; pCR labels agree 100%. Info files and nnU-Net weights downloaded; expert-mask download still running (Synapse account `ekansh0301`)
- [x] B5 I-SPY 1 visit structure: 188 / 222 patients with 4 visits; PE/SER maps and FTV SEG present
- [x] B6 Cohort overlap: `ispy2` and `acrin_6698` share no patients; 985 in Imaging Cohort 1

**Data integrity**

- [x] C1 DCE has 6–8 phases; GE / Siemens / Philips; in-plane 0.57–0.91 mm, slices 1.0–2.5 mm; dcm2niix and our pydicom loader both reconstruct 4D correctly
- [x] C2 Analysis mask = FRACTIONAL **inverse bit mask** (0 = in FTV; bits 1 PE, 2 connectivity, 8 background, 32 outside VOI, 64 OMIT). Decoded FTV **matches published FTV exactly** (6 / 6)
- [x] C3 80% uni-lateral cropped, 20% bi-lateral; one loader handles both
- [x] C4 Cohort flow: 985 → 870 with T3 → **865 eligible** (T0 + T3 masks, pCR known)
- [~] C5 pCR definition (ypT0/is ypN0) recorded in the data card; confirm wording in the TCIA data dictionary
- [~] C6 Overlays generated for 6 patients; regenerate with corrected expert-mask alignment as part of the Tier 1 first batch

**Method smoke tests**

- [x] D1 nnU-Net (held-out fold, first post-contrast phase, z-scored, 1 mm): 7–18 s per volume; 87–100% of prediction inside the UCSF VOI; Dice vs UCSF FTV 0.48–0.78 (one diffuse case 0.19)
- [~] D2 ANTs SyN T0 → T3 runs in 30–77 s per patient on CPU; bed-overlap quality re-measured in the Tier 1 first batch (pilot overlap used misaligned expert masks). Han et al. code not yet tried
- [x] D3 96³ × 3 channels, fp16: batch 8 = 4.1 GB, 1.05 s/step; batch 12 = 5.9 GB (GTX 1080 Ti) → fits 11 GB easily
- [x] D4 Conformal risk control and Neyman–Pearson thresholds: unit tests pass
- [x] D5 Bootstrap CI, DeLong, Clopper–Pearson: unit tests pass
- [x] D6 Prediction-file format (`src/anchor/io/preds.py`)

**Leakage and repo**

- [x] E1 Split frozen: `splits/ispy2_split_v1.csv` (517 / 173 / 175, seed 2026)
- [x] E2 nnU-Net held-out fold known for 864 / 865 patients (`data/mamamia/nnunet_heldout_fold.csv`); held-out T0 Dice on I-SPY 2 = 0.80
- [x] E3 I-SPY 1 and NACT-Pilot outcome files stored read-only in `~/anchor/data/locked/`, unopened
- [x] E4 `scripts/evaluate_test.py` is the only test-split scorer (gate flag required; every access logged)
- [x] Repo skeleton, tests, data card (`reports/DATA_CARD.md`)
- [x] Git repository; Tier 0 commit

**Go / no-go gate: PASSED.** A1–A5 ✓ · B2–B4 ✓ · C4 = 865 ✓ · D4 ✓

**Other findings:**
- MAMA-MIA expert masks share the VOLSER voxel grid but not its header geometry → `load_expert_on_grid()` maps them in index space (Dice vs UCSF FTV 0.57–0.76).
- `/share1` is not mounted on compute nodes, and compute → gateway SSH needs a cluster key → compact data lives in `/home2`.
- PyPI downloads are slow on compute nodes (≈ 130 kB/s).

## Tier 1: Data pipeline and classical baselines

- [ ] T1.1 Full T0 + T3 download (batched, ~100 patients/job) → cropped NIfTI tarballs on `/share1`
- [ ] T1.2 Final CONSORT diagram and data card v1.1
- [ ] T1.4 Volumetric features at T0 / T3 / Δ (FTV, longest diameter, sphericity, BPE)
- [~] T1.5 B0 clinical-only **done (prelim)**: train-CV AUROC 0.70, cal 0.70. B1 FTV on published features (subset): train-CV 0.57–0.68, cal 0.66–0.80. **Gap open:** FTV alone is below the published 0.76, while longest diameter alone gives 0.76. Recheck with our own FTV on all 865 patients
- [~] T1.6 B2 multi-feature + subtype on published features **done (prelim)**: train-CV 0.75, cal 0.82. **Matches published 0.81.** Redo on all 865 patients with our features
- [ ] T1.7 Radiomics features (PyRadiomics, PE-early + SER, T0 / T3 / Δ)
- [ ] T1.8 B3 radiomics models
- [x] T1.9 Evaluation harness `anchor.eval.report` (train/cal metrics + conformal thresholds from cal)
- [ ] **Gate:** B1 within ±0.05 of published; B2 runs end to end

## Tier 2: Certified rule-out (N1) + segmentation shift (N3). Minimum bar

- [ ] T2.1 Probability calibration on the cal split
- [ ] T2.2 Conformal risk control (plain + Mondrian) at α = 5% / 10%; high-probability version; yield-vs-α curves
- [ ] T2.3 100 re-splits of cal + test: variance of yield and FNR
- [ ] T2.4 Segmentation-shift study: nnU-Net on all four visits vs UCSF masks
- [ ] T2.5 B4 (original pitch: nnU-Net on T3 → features)
- [ ] T2.6 Mid-term write-up / slides
- [ ] **Gate:** certified FNR ≤ 10% holds on the I-SPY 2 test split with yield > 0

## Tier 3: ANCHOR model (N2)

- [ ] T3.1 T0 → T3 registration (tumour-preserving; ANTs fallback) + QC
- [ ] T3.2 Tumour-bed features (residual enhancement, SER histogram, bed radiomics)
- [ ] T3.3 B5 deep T3-only 3D ResNet-18
- [ ] T3.4 B6 frozen foundation encoder (MST / Pillar-0) + linear probe
- [ ] T3.5 Siamese T0/T3 model with bed-prior channel; 5-seed ensemble
- [ ] T3.6 Late fusion → calibration → conformal layer
- [ ] T3.7 Ablations (bed prior, Δ, subtype, deep vs tabular, Youden vs conformal, registration, mask source)
- [ ] T3.8 Freeze the model (tagged commit)
- [ ] **Gate:** model frozen; good if ANCHOR yield > B2 at α = 10% in TN and HER2+

## Tier 4: External validation and audit (N4)

- [ ] T4.1 I-SPY 1 preprocessing with the frozen pipeline
- [ ] T4.2 One-shot I-SPY 1 evaluation (unlock labels here): AUROC, yield, observed FNR + Clopper–Pearson; plain vs Mondrian
- [ ] T4.3 Subgroup audit + forest plot
- [ ] T4.4 Decision curves (2–10% thresholds)
- [ ] T4.5 Failure-case gallery
- [ ] T4.6 (Optional) Breast-MRI-NACT-Pilot
- [ ] **Gate:** all final numbers computed

## Tier 5: Stretch (optional)

- [ ] T5.1 Demo app
- [ ] T5.2 DWI / ADC add-on (ACRIN 6698)
- [ ] T5.3 Kinetic habitat maps
- [ ] T5.4 Voxel-level explanations
- [ ] T5.5 MNJ cohort, if approved
- [ ] T5.6 Workshop paper draft

## Writing track

- [x] Data card v1
- [ ] Methods: data + baselines
- [ ] Mid-term slides (Tier 2)
- [ ] Results 1 and 2; discussion ("the bar we do not yet clear")
- [ ] Final report (CLAIM / TRIPOD+AI), talk, code release
