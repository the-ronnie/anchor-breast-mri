# ANCHOR project checklist

Live status of [PROJECT_PLAN.md](PROJECT_PLAN.md). Recipes are in [PREFLIGHT_AND_BASELINES.md](history/PREFLIGHT_AND_BASELINES.md); cluster details in [ADA_SETUP.md](ADA_SETUP.md).
Owners: **E** = Ekansh, **R** = Rohan; from 16 Oct everything open is Ekansh's. Item states as of 29 Oct 2026; wording clean-up 11 Nov 2026 ("guarantee" → target wording in README / paper). Resume from [STATUS.md](STATUS.md).

## Tier 0: Pre-flight checks. **GO (12 Oct 2026)**

**Ada infrastructure**

- [x] A1 Account `research` / QoS `medium`; RTX 2080 Ti 11 GB; driver 570 / CUDA 12.8
- [x] A2 Storage: home 50 GB (23 GB free), `/share1` 100 GB (87 GB free), node scratch ≈ 1.3 TB
- [x] A3 Login and compute nodes reach AWS S3 (IDC downloads)
- [x] A4 Job limits: 40 CPUs, 4 GPUs, 125 GB, 4-day wall; partitions `u22` / `u22-cpu`; always exclude gnode022
- [x] A5 Env `~/envs/anchor` (Python 3.12): torch 2.14 cu126 (GPU verified), MONAI, nnU-Net v2, ANTsPy, SimpleITK, highdicom, idc-index, sklearn, statsmodels, MAPIE. PyRadiomics deferred to Tier 1 (no cp312 wheel). Env Python only works on compute nodes
- [ ] A6 Course dates, report format, talk date (still unknown). MNJ: data not expected, nothing depends on it. **Ekansh**

**Data access**

- [x] B1 IDC inventory (I-SPY 2: T0 717 / T3 634 studies; derived T0 + T3 series ≈ 200 GB)
- [x] B2 Pilot: 20 patients / 159 series / 6.1 GB in 14.5 min (7.2 MB/s) → full T0 + T3 ≈ 265 GB, ≈ 10.5 h single-stream
- [x] B3 Clinical labels: 985 patients, pCR complete, 32.2% pCR
- [x] B4 MAMA-MIA linkage: **864 / 865 eligible patients (99.9%)** have an expert T0 mask; pCR labels agree 100%. Info files, nnU-Net weights and all 1,215 I-SPY/NACT expert masks downloaded (`/share1/.../anchor/mamamia`; working copy in `~/anchor/data/mamamia_share`)
- [x] B5 I-SPY 1 visit structure: 188 / 222 patients with 4 visits; PE/SER maps and FTV SEG present
- [x] B6 Cohort overlap: `ispy2` and `acrin_6698` share no patients; 985 in Imaging Cohort 1

**Data integrity**

- [x] C1 DCE has 6–8 phases; GE / Siemens / Philips; in-plane 0.57–0.91 mm, slices 1.0–2.5 mm; dcm2niix and our pydicom loader both reconstruct 4D correctly
- [x] C2 Analysis mask = FRACTIONAL **inverse bit mask** (0 = in FTV; bits 1 PE, 2 connectivity, 8 background, 32 outside VOI, 64 OMIT). Decoded FTV **matches published FTV exactly** (6 / 6)
- [x] C3 80% uni-lateral cropped, 20% bi-lateral; one loader handles both
- [x] C4 Cohort flow: 985 → 870 with T3 → **865 eligible** (T0 + T3 masks, pCR known)
- [~] C5 pCR definition (ypT0/is ypN0) recorded in the data card; confirm wording in the TCIA data dictionary
- [x] C6 Pipeline QC overlays (40 patients, `reports/qc/`): registration aligns anatomy; bed covers prior tumour site; residual FTV mostly inside the bed; nnU-Net over-segments at T3

**Method smoke tests**

- [x] D1 nnU-Net (held-out fold, first post-contrast phase, z-scored, 1 mm): 7–18 s per volume; 87–100% of prediction inside the UCSF VOI; Dice vs UCSF FTV 0.48–0.78 (one diffuse case 0.19)
- [x] D2 ANTs SyNRA (early phase, Mattes): 30–110 s / patient; warped-VOI Dice median 0.71; residual T3 FTV inside bed 53% vs 29% without registration. Han et al. code → extension X3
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

- [x] T1.1 **Done 13 Oct: 865 / 865 patients (feature v2).** Last 59 re-run from the IDC GCS bucket (AWS was ~10× slower from compute nodes). per-patient pipeline (`anchor.pipeline`), 4 GPU shards (jobs 17501–17504). Download → FTV/VOI decode → expert mask → features → SyN registration → bed → nnU-Net → 96³ crop (~8.5 MB/patient in `/home2`). ≈ 5 min/patient/shard → ETA ≈ 18–20 h
- [x] T1.2 CONSORT diagram (`reports/fig_consort.png`) and data card v1.1 (16 Oct)
- [~] T1.4 **Feature v2** (12 Oct): FTV exact (ρ = 1.000 vs published); LD on largest component (ρ ≈ 0.52 vs published, same scale); sphericity (overall, ρ ≈ 0.8); PE / SER from DCE phases; BPE proxy (does **not** replicate published BPE → also report B2-published). v1 features from the first 237 patients are being recomputed
- [~] T1.5 B0 clinical-only **done (prelim)**: train-CV AUROC 0.70, cal 0.70. B1 FTV on published features (subset): train-CV 0.57–0.68, cal 0.66–0.80. **Gap open:** FTV alone is below the published 0.76, while longest diameter alone gives 0.76. Recheck with our own FTV on all 865 patients
- [~] T1.6 B2 multi-feature + subtype on published features **done (prelim)**: train-CV 0.75, cal 0.82. **Matches published 0.81.** Redo on all 865 patients with our features
- [x] T1.7 Radiomics done for 865 patients (120 features, 5 min with 5 processes). `anchor.features.radiomics_lite` (NumPy first-order + 3D GLCM on PE / SER from crops; 120 features) written and tested; runs after the pipeline. PyRadiomics dropped (no cp312 wheel)
- [x] T1.8 B3 radiomics (L1): CV 0.781, cal 0.730
- [x] T1.9 Evaluation harness `anchor.eval.report` (train/cal metrics + conformal thresholds from cal)
- [x] **Gate PASSED (13 Oct):** test AUROC B1 0.717 (published 0.70), B2 0.784 (published 0.81). [reports/tier1_gate.md](../reports/tier1_gate.md)

## Tier 2: Certified rule-out (N1) + segmentation shift (N3). Minimum bar

- [x] T2.1 Platt recalibration on the cal split
- [x] T2.2 Rule-out on all baselines (cal half-splits). α = 10%: % of pCR cleared B0 32, B2 29, B3 31, B4 25, ANCHOR-tab 36
- [x] T2.3 100 re-splits of cal + test (final gate): ANCHOR mean FNR 0.099 (10th–90th 0.05–0.16), 45% of pCR cleared (32–59%); B2 30%
- [x] T2.4 Segmentation shift on all 690 train + cal patients: T0 Dice vs expert 0.86; at T3 nnU-Net non-empty in **91% of pCR** patients (n = 234); T3 Dice vs UCSF FTV 0.009 (T1/T2 → extension X1)
- [x] T2.5 B4 nnU-Net volumes: CV 0.700, cal 0.708
- [ ] T2.6 Mid-term write-up / slides
- [x] **Gate PASSED (13 Oct):** ANCHOR-tab on test: AUROC 0.843, FNR 0.070 at α = 10%, 36.7% of pCR cleared. [reports/tier2_gate.md](../reports/tier2_gate.md)

## Tier 3: ANCHOR model (N2)

- [x] T3.1 ANTs SyNRA on early phase (Mattes), 1.5 mm for images > 10M voxels: warped-VOI Dice median 0.71; residual T3 FTV inside bed 0.53 vs 0.29 identity. Done for all 865
- [x] T3.2 Bed features + bed radiomics for all 865. ANCHOR-tab (B2 + bed): CV 0.778, cal 0.774, test 0.843
- [x] T3.3 B5 `b5_t3` done (weights saved, I-SPY 1 scored): CV 0.663, cal 0.720
- [ ] T3.4 B6 frozen foundation encoder (MST / Pillar-0) + linear probe
- [x] T3.5 Siamese `anchor` CV 0.701 / cal 0.708 (weights saved, I-SPY 1 scored). Ablations: `anchor_nobed` 0.655 / 0.737; `anchor_t3only` 0.717 / 0.742
- [x] T3.6 ANCHOR fused (tab-core + Siamese stacker): CV 0.777, cal 0.786 (DeLong p = 0.040 vs B2); 33% of pCR cleared at α = 10%; deferral 14.5%
- [x] T3.7 Ablation table ([reports/tier3_ablation.md](../reports/tier3_ablation.md)). Youden cutoff → FNR 0.31 vs conformal 0.09. Registration-variant and mask-source ablations not run (limitations)
- [x] T3.8 Frozen: git tag `tier3-freeze`
- [x] **Gate (14 Oct):** minimum PASSED (frozen, ablations reported); "good" criterion NOT met (TN +6, HER2+ −4 points vs B2, intervals include 0). [reports/tier3_gate.md](../reports/tier3_gate.md)

## Tier 4: External validation and audit (N4)

- [x] T4.1 I-SPY 1 preprocessing with the frozen pipeline: 121 processed, **117** after the pre-registered ≥3-phase rule; radiomics done; nnU-Net pass running. [Pre-registration](../reports/tier4_preregistration.md) committed; `evaluate_external.py --check` passes
- [x] T4.2 I-SPY 1 one-shot (n = 112): **ANCHOR AUROC 0.847, FNR 0.098 (0.043–0.183) at α = 10%, 60% of pCR cleared** — miss rate within target. BPE-using models broke it (FNR 0.22–0.23); Mondrian worse than plain. [reports/tier4_external.md](../reports/tier4_external.md)
- [x] T4.3 Subgroup audit + forest plot ([reports/tier4_final.md](../reports/tier4_final.md))
- [x] T4.4 Decision curves: at 2–10% no model beats operate-on-all (almost no predicted risk < 10%); differences only ≥ 30% → triage-to-biopsy framing
- [x] T4.5 Failure gallery: 14 cleared residual cases (12 TN / HER2+; mostly no T3 enhancement; 3 registration failures). `reports/failures/`
- [x] T4.6 Breast-MRI-NACT-Pilot (E2, 16–17 Oct): all models incl. fused ANCHOR (`reports/e2_summary.md`)
- [x] **Gate (14 Oct): all final numbers computed.** Test-split accesses: tier1 ×2, tier2 ×1, final ×1; I-SPY 1 unlock ×1 (all logged)

## Tier 5: Extensions (if time; details in PROJECT_PLAN.md)

**A. Strengthen the core**
- [x] X1 4-timepoint segmentation shift (B3, `reports/b_summary.md`)
- [ ] X2 B6 foundation-encoder baseline (weights via laptop)
- [ ] X3 Tumour-preserving registration vs ANTs
- [x] X4 Registration-quality deferral (C1) and bed-margin sensitivity (C2)
- [x] X5 Weighted conformal + local recertification (A1); vendor / site audit (C3, E3); subtype-mix CRC (S2)
- [x] X6 Second external test: Breast-MRI-NACT-Pilot

**B. New evidence**
- [x] X7 Early-decision variant: staged T2 / T3 certification (B4)
- [x] X8 DWI / ADC add-on (ACRIN-6698): D3, no overall gain (`reports/c6_d3_summary.md`)
- [ ] X9 Kinetic habitat maps
- [~] X10 Pretrained encoder: MedicalNet initialisation tried, no gain (`reports/x6_p4_summary.md`); self-supervised pretraining not tried

**C. Presentation and impact**
- [x] X11 Demo app (`app/anchor_demo.py`): step-by-step pipeline replay on 9 real cases (18 Oct)
- [x] X12 Clinical-impact table per 100 patients with biopsy pathway (A5, `reports/a5_summary.md`)
- [x] X13 Voxel attribution overlays: Grad-CAM + occlusion (`reports/x5_summary.md`, `reports/fig_x5_gradcam.png`)
- [ ] X14 MNJ cohort: optional bonus only (data not expected)
- [ ] X15 Workshop paper draft

## Writing track

- [x] Data card v1
- [~] Report draft v0.1 (`paper/ANCHOR_report_draft.md`): all sections except the four-visit study; format / length still unknown
- [x] Methods: data + baselines (in the draft)
- [x] Weekly updates: update 1 (12 Oct, Beamer), update 2 (Tiers 1–3, 4 slides, online deck), update 3 (26 Oct, Beamer `slides/update3/` + speaker script). Updates 4–7 mapped in STATUS.md
- [ ] Update 4 (NACT-Pilot, decision curves + re-split variance, recertification + monitoring, transportability screen)
- [x] Final paper v2 (`paper/ANCHOR_report.pdf`, 20 pages, 43 DOI-verified references); [ ] fit to course format once known
- [x] Reproducibility: requirements files, `REPRODUCE.md`, fresh-clone test (36 / 36 analysis scripts)
- [x] Backups: Ada `/share1` + private HF (`Ekansh112/anchor-data`, `Ekansh112/anchor-models`), all sha256-verified; [ ] make repo + HF public (user)
- [ ] MNJ: feedback + aggregate statistics from the assigned contact (email + one-page outline sent 27 Oct; CC coordinator and all professors on every reply); MNJ-adjusted threshold if numbers arrive
- [ ] Results 1 and 2; discussion ("the bar we do not yet clear")
- [~] Final report: TRIPOD+AI / CLAIM map drafted (`reports/reporting_checklists.md`); report, talk, code release to do

## Future-work items (FUTURE_WORK_REVIEW.md), Ekansh from 16 Oct

- [x] A1 local recertification (`reports/a1_summary.md`)
- [~] A2 decision-focused training: tabular / fusion layer done, no robust gain (`reports/a2_summary.md`); GPU version low priority
- [x] A3 subgroup-conditional thresholds (`reports/a3_summary.md`)
- [x] A4 false-omission rate via conformal selection (`reports/a4_summary.md`)
- [x] A5 MRI + biopsy pathway (`reports/a5_summary.md`)
- [x] A6 feature-transportability screen (`reports/a6_summary.md`)
- [x] B1–B4 four-visit study (`reports/b_summary.md`)
- [x] C1 registration-QC deferral (`reports/c1_summary.md`)
- [x] C5 RCB / RFS on I-SPY 1 (`reports/c5_summary.md`)
- [x] C3 vendor audit (`reports/c3_summary.md`)
- [x] C2 bed margin (`reports/c2_summary.md`)
- [x] B5 trajectory-aware deep model (jobs 25353 / 25354, 18 Oct): four-visit CNN = its T0 + T3 control, transfers worse; not in v2 ([b5_summary.md](../reports/b5_summary.md))
- [x] C4 phase-count / protocol robustness: P4 abbreviated protocol + X8 late-phase timing (`reports/p4_abbreviated.md`, `reports/x8_summary.md`)
- [x] E2 NACT-Pilot external test incl. fused ANCHOR (`reports/e2_summary.md`)
- [x] E1 QIN-Breast feasibility checked 17 Oct: deferred (`reports/e1_qin_feasibility.md`: no subtype, last scan not always pre-surgery, no DCE masks)
- [x] Round 2 (17 Oct): E3 internal–external validation, C3b harmonisation, C6 deferral signals, D3 ADC (`reports/e3_c3b_summary.md`, `reports/c6_d3_summary.md`)
- [x] Round 2: C7 learning curve, A7 subtype-aware models, A8 three-way decision (`reports/c7_summary.md`, `a7_summary.md`, `a8_summary.md`)
- [x] Demo app (`app/anchor_demo.py`, Gradio; NACT locally, I-SPY crops to copy on LAN)
- [x] I-SPY 1 four-visit features (`anchor.longitudinal --cohort ispy1`, job 25437): 121 / 121, 0 errors; B5 models scored on I-SPY 1 (`scripts/score_external_long.py`)
- [x] ANCHOR v2 (pre-registered; one logged look 18 Oct): I-SPY 2 test FNR 0.061, 42% of pCR cleared (frozen 32%); I-SPY 1 FNR 0.134, 67% (frozen 60%), extra misses all TN; staged rule 10% at T2 ([v2_summary.md](../reports/v2_summary.md), post hoc [v2_posthoc.md](../reports/v2_posthoc.md))
- [x] Demo app cases for I-SPY 2 / I-SPY 1 / NACT: 9 real cases via `--demo-stages` export (18 Oct)
- [x] Round 3 (18 Oct): R1 radiologist benchmark, S2 subtype-mix CRC (pre-registered), F1 statistics pack + TRIPOD/CLAIM map, P4 abbreviated protocol, X5 interpretability, X6 MedicalNet Siamese, G7 v2 / TN guard on NACT (pre-registered), X8 synthetic shifts (`reports/{r1,s2,f1,x5,x6_p4,g7,x8}_summary.md`)
- [x] Round 4 (18 Oct): E9 repeated re-splits (trajectory gain not robust) and N10 new-enhancement flag (negative), both pre-registered (`reports/e9_summary.md`, `reports/n10_summary.md`)
- [x] NACT-Pilot four-visit features (`anchor.longitudinal --cohort nact`, job 26039): 64 / 64, 0 errors
- [x] Round 5 (19 Oct, pre-registered in `reports/round5_preregistration.md`): H2 / H3 treatment arm, demographics and staged-rule robustness; H6 prognosis (negative); H7 MNJ protocol; H8 women ≥ 60; numbers audit; report draft v1 with figures and verified references
- [x] X5b: occlusion shows the CNN uses the tumour bed; Grad-CAM unfaithful, withdrawn from figures (`reports/x5b_summary.md`)
- [x] H1 automation audit (nnU-Net T0 outline instead of expert): acceptable on all criteria, see `reports/h1_summary.md`
- [x] H4 post-treatment nnU-Net: both pre-registered criteria failed (95% of pCR called "tumour"; 12% vs 17% cleared), see `reports/h4_summary.md`
- [x] Demo occlusion maps: all 9 cases (job 28957), app shows occlusion instead of Grad-CAM
- [ ] D2, D4, G1–G4 (E3 MNJ: optional, not expected)


## FUTURE-AI trustworthiness work (13 Nov 2026)

- [x] Read the guideline's 30 recommendations; mapping with honest status: `reports/future_ai_checklist.md` (11 done, 17 partial, 2 not done)
- [x] Y5 sensitivity / specificity table (also `paper/latex/tab_sens_spec.tex`)
- [x] Y1 / Y1b fairness metrics and mitigation tested; Y2 / Y2b / Y2c uncertainty and calibration fixes; Y3 / Y3b robustness and fixes; Y4 explanation evaluation; Y6 QC validation
- [x] Code: `src/anchor/qc.py`, `audit_log.py`, `monitor.py`, `explain.py`; `scripts/audit_report.py`; 17 new tests
- [x] Documents in `docs/future_ai/` (intended use, leaflet, technical document, risk register, governance plan, evaluation plan, regulatory / ethics, user guide, stakeholder log)
- [ ] DICOM de-identification tool and validation
- [x] CNN occlusion deletion / insertion test on Ada (`reports/y4b_occlusion_faithfulness.md`, 60 calibration patients, 4 GPUs)
- [ ] Clinician interviews, usability study, hospital interface
- [ ] Ethics approval, data-sharing agreement, data protection impact assessment, regulatory classification
- [ ] Local validation and silent phase at the partner hospital
