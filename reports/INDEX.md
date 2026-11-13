# Reports index

Every experiment has a short **summary** (start there) and a **detail** file written by its script. Headline numbers and the verdict for each are in [STATUS.md](../docs/STATUS.md) → Results. Pre-registrations are listed at the end; every look at outcome labels is logged in [test_access_log.csv](test_access_log.csv).

> **ID note.** The IDs in this index are the ones used in the paper and `docs/STATUS.md`. `docs/PROJECT_PLAN.md` and `docs/FUTURE_WORK_REVIEW.md` reuse some of them for the original plan: there X5 = guarantee robustness, X6 = second external test (done as E2), X8 = DWI / ADC add-on (done as D3), E3 = MNJ cohort (not obtained). Here X5 / X5b = interpretability, X6 = MedicalNet initialisation, X8 = synthetic acquisition shifts, E3 = held-out sites and vendors.

## 1. Building and freezing ANCHOR (tiers 1–4)
| ID | Question | Summary / detail |
|---|---|---|
| Data | Cohort, splits, definitions | [DATA_CARD.md](DATA_CARD.md) |
| Tier 1 | Baselines (FTV, multi-feature, radiomics, nnU-Net) | [tier1_gate.md](tier1_gate.md) · [tier1_baselines.md](tier1_baselines.md) |
| Tier 2 | Rule-out on cal (CRC α = 0.10) | [tier2_gate.md](tier2_gate.md) · [tier2_rule_out.md](tier2_rule_out.md) |
| Tier 3 | Ablations; model frozen | [tier3_gate.md](tier3_gate.md) · [tier3_ablation.md](tier3_ablation.md) |
| Tier 4 | I-SPY 1 one-shot external test; final gate | [tier4_external.md](tier4_external.md) · [tier4_final.md](tier4_final.md) |

## 2. Does the miss-rate target transfer?
| ID | Question | Summary / detail |
|---|---|---|
| E2 | Second external test (NACT-Pilot) | [e2_summary.md](e2_summary.md) · [e2_nact.md](e2_nact.md) |
| E3 + C3b | Held-out sites / vendors; label-free harmonisation | [e3_c3b_summary.md](e3_c3b_summary.md) · [e3_internal_external.md](e3_internal_external.md) · [c3b_harmonisation.md](c3b_harmonisation.md) |
| E9 | Is a single split's yield luck? (200 re-splits) | [e9_summary.md](e9_summary.md) · [e9_resplits.md](e9_resplits.md) |
| C3 | Per scanner vendor | [c3_summary.md](c3_summary.md) · [c3_vendor_audit.md](c3_vendor_audit.md) |
| A6 | Label-free feature-transportability screen | [a6_summary.md](a6_summary.md) · [a6_transportability.md](a6_transportability.md) |
| X8 | Synthetic acquisition shifts | [x8_summary.md](x8_summary.md) · [x8_robustness.md](x8_robustness.md) |
| E1 | QIN-Breast as a third cohort (not usable) | [e1_qin_feasibility.md](e1_qin_feasibility.md) |

## 3. Deploying at a new hospital
| ID | Question | Summary / detail |
|---|---|---|
| A1 | Local recertification and online monitoring | [a1_summary.md](a1_summary.md) · [a1_recertify.md](a1_recertify.md) · [a1_monitoring.md](a1_monitoring.md) |
| S2 | Subtype mix: label-free mix-weighted threshold | [s2_summary.md](s2_summary.md) · [s2_subtype_mix.md](s2_subtype_mix.md) |
| H8 | Women ≥ 60: mechanism and age-mix weighting | [h8_summary.md](h8_summary.md) · [h8_age.md](h8_age.md) |
| H2 / H3 | Treatment arms and patient groups; staged rule robustness | [h2_h3_summary.md](h2_h3_summary.md) · [h2_subgroups.md](h2_subgroups.md) · [h3_staged.md](h3_staged.md) |
| A3 | Per-subtype thresholds | [a3_summary.md](a3_summary.md) · [a3_subgroup.md](a3_subgroup.md) |
| A4 | Certifying the false-omission rate | [a4_summary.md](a4_summary.md) · [a4_false_omission.md](a4_false_omission.md) |
| A8 | Three-way decision (clear / defer / surgery) | [a8_summary.md](a8_summary.md) · [a8_three_way.md](a8_three_way.md) |
| C1 | Defer when registration fails | [c1_summary.md](c1_summary.md) · [c1_reg_deferral.md](c1_reg_deferral.md) |
| C6 + D3 | Uncertainty signals; diffusion MRI | [c6_d3_summary.md](c6_d3_summary.md) · [c6_deferral_signals.md](c6_deferral_signals.md) · [d3_dwi.md](d3_dwi.md) |
| N10 | New-enhancement deferral flag | [n10_summary.md](n10_summary.md) · [n10_new_enhancement.md](n10_new_enhancement.md) |
| H1 | Fully automatic pipeline (no expert outline) | [h1_summary.md](h1_summary.md) · [h1_automation.md](h1_automation.md) |
| H7 | Validation protocol for MNJ | [h7_mnj_protocol.md](h7_mnj_protocol.md) |

## 4. Clinical meaning
| ID | Question | Summary / detail |
|---|---|---|
| A5 | MRI + biopsy pathway per 100 patients | [a5_summary.md](a5_summary.md) · [a5_biopsy_pathway.md](a5_biopsy_pathway.md) |
| C5 | How bad are the misses (RCB, recurrence)? | [c5_summary.md](c5_summary.md) · [c5_rcb_rfs.md](c5_rcb_rfs.md) |
| R1 | ANCHOR vs the radiologist | [r1_summary.md](r1_summary.md) · [r1_radiologist.md](r1_radiologist.md) |
| H6 | Is the score prognostic? | [h6_summary.md](h6_summary.md) · [h6_prognosis.md](h6_prognosis.md) |

## 5. Four visits and ANCHOR v2
| ID | Question | Summary / detail |
|---|---|---|
| B1–B4 | Four-visit study; segmentation shift | [b_summary.md](b_summary.md) · [b_longitudinal.md](b_longitudinal.md) |
| B5 | Four-visit deep model | [b5_summary.md](b5_summary.md) · [b5_results.md](b5_results.md) |
| v2 | ANCHOR v2 (trajectory features), one logged test look | [v2_summary.md](v2_summary.md) · [v2_results.md](v2_results.md) · [v2_posthoc.md](v2_posthoc.md) |
| G7 | v2 and TN-guarded v2 on NACT-Pilot | [g7_summary.md](g7_summary.md) · [g7_nact_v2.md](g7_nact_v2.md) |

## 6. Models and interpretability
| ID | Question | Summary / detail |
|---|---|---|
| A2 | Training for the decision | [a2_summary.md](a2_summary.md) · [a2_decision_training.md](a2_decision_training.md) |
| A7 | Subtype-aware models | [a7_summary.md](a7_summary.md) · [a7_subtype_models.md](a7_subtype_models.md) |
| C2 | Tumour-bed margin | [c2_summary.md](c2_summary.md) · [c2_margin.md](c2_margin.md) |
| C7 | Learning curve | [c7_summary.md](c7_summary.md) · [c7_learning_curve.md](c7_learning_curve.md) |
| X5 | What drives ANCHOR? | [x5_summary.md](x5_summary.md) · [x5_tabular.md](x5_tabular.md) · [x5_deep.md](x5_deep.md) |
| X5b | Occlusion vs Grad-CAM (Grad-CAM unfaithful) | [x5b_summary.md](x5b_summary.md) · [x5b_occlusion.md](x5b_occlusion.md) |
| X6 / P4 | Pretrained CNN; abbreviated protocol | [x6_p4_summary.md](x6_p4_summary.md) · [x6_deep_variants.md](x6_deep_variants.md) · [p4_abbreviated.md](p4_abbreviated.md) |
| H4 | Post-treatment segmenter (does training on treated scans fix segmentation?) | [h4_summary.md](h4_summary.md) · [h4_t3_segmenter.md](h4_t3_segmenter.md) |

## 6b. Trustworthiness (FUTURE-AI) analyses, 13 Nov 2026 (post hoc, descriptive; all logged)
Mapping to the 30 recommendations and what is still open: [future_ai_checklist.md](future_ai_checklist.md). Documents: [docs/future_ai/](../docs/future_ai/).
| ID | Question and what was fixed | Report |
|---|---|---|
| Y1 / Y1b | Fairness metrics (TPR, FPR, parity) over 6 attributes; mitigation: group-wise thresholds, guards, stricter alpha, matched-specificity benchmark | [y1_fairness.md](y1_fairness.md) · [y1b_fairness_guards.md](y1b_fairness_guards.md) |
| Y2 / Y2b / Y2c | Calibration (with CIs) and uncertainty; five label-free uncertainty signals tested (none shown to help); calibration transfer fix (local intercept) | [y2_uncertainty_confidence.md](y2_uncertainty_confidence.md) · [y2b_uncertainty_signals.md](y2b_uncertainty_signals.md) · [y2c_calibration_transfer.md](y2c_calibration_transfer.md) |
| Y3 / Y3b | Robustness stress tests; fixes: no-late-phase variant, kinetic augmentation, local recertification, defer-on-missing | [y3_robustness.md](y3_robustness.md) · [y3b_robustness_fixes.md](y3b_robustness_fixes.md) |
| Y4 / Y4b | Quantitative evaluation of explanations (tabular exact, group level more stable); CNN occlusion deletion / insertion test on Ada | [y4_explainability.md](y4_explainability.md) · [y4b_occlusion_faithfulness.md](y4b_occlusion_faithfulness.md) |
| Y5 | Sensitivity, specificity, NPV, PPV with exact CIs | [y5_sens_spec.md](y5_sens_spec.md) |
| Y6 | Validation of the quality-control rules on real data | [y6_qc_validation.md](y6_qc_validation.md) |

## 7. Methods and process
- Statistics pack: [f1_summary.md](f1_summary.md) · [f1_stats_pack.md](f1_stats_pack.md)
- Reporting checklists (TRIPOD+AI, CLAIM): [reporting_checklists.md](reporting_checklists.md)
- Numbers audit (27 / 27 headline numbers re-derived): [audit_2026-10-19.md](audit_2026-10-19.md)
- Pre-registrations: [tier4](tier4_preregistration.md) · [E2](e2_nact_preregistration.md) · [v2](v2_preregistration.md) · [S2](s2_preregistration.md) · [G7](g7_preregistration.md) · [round 4](round4_preregistration.md) · [round 5](round5_preregistration.md)
- Planning notes: [lit_scan_2026-10-14.md](lit_scan_2026-10-14.md) · [future_work_user_ideas.md](future_work_user_ideas.md)
- Superseded files: [archive/](archive)
