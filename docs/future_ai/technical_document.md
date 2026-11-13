# ANCHOR technical document (model card)

FUTURE-AI **Traceability 2 (ii)**. For developers, hospitals and regulators. Research prototype.

## Identification

| | |
|---|---|
| Name / version | ANCHOR (fused), frozen at git tag `tier3-freeze`; threshold λ = 0.4764258751172245 |
| Task | Rule-out of residual breast cancer after neoadjuvant chemotherapy from DCE-MRI (T0 and T3); positive class = residual disease (not ypT0/is ypN0) |
| Output | score in [0, 1]; decision CLEAR (score < λ) / SURGERY / DEFER (`src/anchor/qc.py`) |
| Weights and data | Hugging Face (private): `Ekansh112/anchor-models` (weights, `frozen_params.json`) and `datasets/Ekansh112/anchor-data`; every archive has a sha256 in `MANIFEST.txt` |
| Code | `src/anchor/`; reproduction: `REPRODUCE.md` (analyses from frozen predictions, deep scores from weights, pipeline from raw scans) |

## Data

I-SPY 2 / ACRIN-6698 (development): 865 eligible patients (571 residual / 294 pCR), frozen split seed 2026: train 517 / calibration 173 / test 175; scanners GE 556, Siemens 213, Philips 98. External: I-SPY 1 (112 labelled: 82 / 30) and Breast-MRI-NACT-Pilot (46 labelled: 41 / 5), both from the UCSF / I-SPY network. Expert T0 masks from MAMA-MIA. Public data under TCIA / IDC terms (`reports/DATA_CARD.md`). Attributes available: age, race, ethnicity, treatment arm, subtype, scanner. All patients are female (sex/gender cannot be analysed).

## Pipeline

1. Load T0 and T3 DCE phases; compute PE and SER from the phases; FTV from the trial analysis mask (the trial's FTV and VOI definitions; a new site needs its own).
2. Register T0 to T3 (ANTs SyNRA); warp the T0 tumour outline (expert, or nnU-Net automatic) and dilate by 5 mm: the **tumour bed**.
3. Bed features and shape / volume features; 96³ crops at 1 mm in T3 space.
4. **Tabular head** (ANCHOR-tab-core): L2 logistic regression on 15 standardised inputs plus subtype indicators; the site-specific BPE proxy and the bed enhancement fraction are deliberately excluded.
5. **Siamese 3D ResNet-18** (MONAI): shared encoder on T0 and T3 crops (3 phases plus the bed mask each), head on [f3, f3 − f0]; AdamW, lr 3e-4, weight decay 1e-4, 40 epochs, batch 8, class-weighted BCE, flips and intensity augmentation; 5 seeds averaged plus left-right flip.
6. **Stacker**: logistic regression on standardised logits (tab 0.868, deep 0.267, intercept 0.588).
7. **Threshold**: conformal risk control at α = 0.10 on the 114 residual patients of the calibration split (`src/anchor/conformal/crc.py`).
8. Quality control and logging: `src/anchor/qc.py`, `src/anchor/audit_log.py`, `src/anchor/monitor.py`.

## Performance (frozen model; CIs are exact / bootstrap 95%)

| Cohort | AUROC | Sensitivity | Specificity | NPV |
|---|---|---|---|---|
| I-SPY 2 cal (threshold set here) | 0.786 | 91.2% (84.5-95.7) | 32.2% (20.6-45.6) | 0.66 |
| I-SPY 2 held-out test | 0.846 | 94.8% (89.0-98.1) | 31.7% (20.3-45.0) | 0.76 |
| I-SPY 1 (pre-registered one-shot) | 0.847 | 90.2% (81.7-95.7) | 60.0% (40.6-77.3) | 0.69 |
| NACT-Pilot (pre-registered) | not interpretable (5 pCR) | 100% (91.4-100) | 20% | not interpretable |

Source: `reports/y5_sens_spec.md`. A conventional Youden cut-off on the same scores gives 71% sensitivity on the test split (`y5`), i.e. a miss rate of about 29%.

## Subgroups, robustness, uncertainty, explanations (all post hoc, descriptive)

- **Fairness:** `reports/y1_fairness.md` (200 re-splits; TPR lowest in triple-negative 83%, women 60+ 81%, Philips and Siemens 85%) and the fixes tested in `reports/y1b_fairness_guards.md`.
- **Robustness:** X8 (13 image-level shifts), `reports/y3_robustness.md` and `reports/y3b_robustness_fixes.md` (late-phase kinetic shift is the main weakness; no-late-phase variant, local recertification and defer-on-missing tested).
- **Uncertainty and confidence:** `reports/y2_uncertainty_confidence.md`, `y2b_uncertainty_signals.md`, `y2c_calibration_transfer.md`. The score is mildly under-confident on I-SPY 2 hold-out data (slope 1.4) and not calibrated across sites: show decisions, not probabilities.
- **Explanations:** tabular head exact and stable at group level; CNN occlusion maps (`reports/x5b_summary.md`) tested by deletion / insertion on 60 calibration patients (`reports/y4b_occlusion_faithfulness.md`); `reports/y4_explainability.md`.
- **Quality control:** `reports/y6_qc_validation.md`.

## Limitations (summary)

Retrospective trial data from one network; all external cohorts from the same network; NPV about 0.7 so the rule is a triage to biopsy; uneven protection across subtype, age and scanner; trial FTV and VOI definitions needed; the cancers it wrongly clears look like responders and are not flagged by any label-free uncertainty signal tested; no inter-reader study, no usability study, no patient involvement.

## Evaluation integrity

Frozen split, model frozen before any external look, pre-registrations in `reports/*preregistration*.md`, every look at held-out outcomes logged in `reports/test_access_log.csv`; the FUTURE-AI analyses (Y1 to Y6) are post hoc and logged as such.

## Maintenance

Updates are new versions with a new tag and hashes, evaluated against the same plan (`evaluation_plan.md`) and approved under `governance_monitoring_plan.md`. No silent change of weights or threshold.
