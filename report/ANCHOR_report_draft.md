# Certified rule-out of residual breast cancer after neoadjuvant chemotherapy from longitudinal DCE-MRI

*Draft v0.1 (16 Oct 2026). Topics in AI for Healthcare, IIIT Hyderabad; clinical partner MNJ Institute of Oncology. Authors: Ekansh Goyal, Rohan Agarwal.*

> Drafting notes: every number below is taken from a committed file in `reports/` (cited in brackets). Section 6 (four-visit study) is a placeholder until the Ada run (job 24250/24254) lands. Course format / length are not known yet; this draft targets ≈ 8–10 pages plus appendix. References marked † still need checking against the original paper.

## Abstract

After neoadjuvant chemotherapy (NAC), 18% of breast-cancer patients overall and 30–50% of triple-negative (TN) and HER2-positive patients have no residual invasive cancer (pathological complete response, pCR), yet all undergo surgery. MRI alone has not been accurate enough to replace surgery. We ask a narrower, testable question: can MRI pick out patients for a biopsy work-up *with a guaranteed cap on the share of residual cancers that are missed*? We built ANCHOR on 865 public I-SPY 2 patients: the pre-treatment (T0) MRI is registered onto the pre-surgery (T3) MRI, the expert T0 tumour mask is carried forward as a tumour-bed prior, residual enhancement and kinetics are measured inside the bed, a Siamese 3D CNN reads T0/T3 crops, and the fused score is thresholded by conformal risk control (CRC) so that the false-negative rate (FNR) is ≤ α. On the held-out I-SPY 2 test split ANCHOR reached AUROC 0.846 with an observed FNR of 0.052 at α = 10%, clearing 32% of pCR patients; in a pre-registered one-shot external test on I-SPY 1 (n = 112) the guarantee held (FNR 0.098, 95% CI 0.043–0.183) and 60% of pCR patients were cleared. Models that used site-specific features (background parenchymal enhancement) broke the guarantee externally (FNR 0.22–0.23). A pretrained tumour segmenter marked "tumour" at T3 in 91% of pCR patients, motivating the bed prior. Extension analyses show that (i) ≈ 20–30 labelled patients at a new site re-certify a broken threshold and an anytime-valid monitor detects a broken guarantee within ≈ 70 patients; (ii) MRI triage followed by a 50%-sensitive core biopsy would miss 2–4% of residual cancers while sparing 10–15 surgeries per 100 patients; but (iii) the residual cancers the rule clears are mostly RCB II–III and half relapse, so the rule is a triage-to-biopsy tool, not an omission rule.

## 1. Introduction

- **Clinical problem.** pCR (ypT0/is ypN0) after NAC carries much better event-free and overall survival (CTNeoBC pooled analysis, Cortazar 2014†). Surgery-omission trials select candidates with imaging and confirm with image-guided biopsy (Kuerer 2022/2025†, MICRA, RESPONDER†, NRG-BR005); biopsy sensitivity for residual disease ranges from ≈ 50% (NRG-BR005, Basik 2025) to ≈ 95% (intelligent vacuum-assisted biopsy, Pfob 2022).
- **What MRI models achieve.** Functional tumour volume (FTV) models reach AUC 0.70–0.81 on the pre-surgery scan (Hylton 2012†, Li 2020); deep radiomics did not beat volume + subtype in the multicentre LIMA study (Janse 2025). AUROC does not tell a surgeon how many cancers a decision rule would miss.
- **Our framing.** Treat the model as a *rule-out*: clear a patient only if residual disease can be excluded at a pre-set miss rate α (10% primary, 5% secondary), with a finite-sample guarantee, and test whether the guarantee survives a change of cohort.
- **Contributions.** N1: certified rule-out with conformal risk control on public data; N2: a tumour-bed-aware longitudinal model (T0 mask carried to T3); N3: evidence that pre-treatment segmenters fail after NAC; N4: pre-registered external validation and audit; plus extension analyses on deployment (recertification, monitoring, transportability), clinical pathway (biopsy) and failure severity (RCB, recurrence).

## 2. Data

![Cohort flow](../reports/fig_consort.png)

- **Development: I-SPY 2 + ACRIN-6698** (TCIA / NCI Imaging Data Commons). 985 patients in Imaging Cohort 1 → 870 with a T3 MRI → **865 eligible** (UCSF analysis masks at T0 and T3, pCR known; pCR 34%) [DATA_CARD]. Subtypes: HR+/HER2− 340 (pCR 17%), HR+/HER2+ 139 (37%), HR−/HER2+ 73 (67%), TN 313 (43%). Frozen split v1 (seed 2026, stratified by subtype × pCR): 517 train (5 CV folds) / 173 calibration / 175 test.
- **Expert T0 masks and segmenter:** MAMA-MIA (Synapse; 864 / 865 patients linked).
- **External: I-SPY 1** (ACRIN 6657): 222 → 121 with T0 and T3 DCE + FTV segmentation → 117 after the pre-registered ≥ 3-phase rule → **112 labelled** (82 residual, 30 pCR; 27% pCR) [tier4_preregistration, tier4_external]. Older era, 3–6-phase DCE (I-SPY 2: 6–8), site-specific FTV thresholds.
- **Label.** Positive class = residual disease (non-pCR). I-SPY 1 additionally provides RCB class and recurrence-free survival (RFS).
- **Scanners.** Pre-surgery DCE vendor: I-SPY 2 GE 556 / Siemens 213 / Philips 98; I-SPY 1 GE 76 / Siemens 26 / Philips 10 [c3_vendor_audit].

## 3. Methods

### 3.1 Imaging pipeline (frozen, `src/anchor/pipeline.py`)
1. Decode the UCSF VOLSER analysis mask (inverse bit mask): FTV and the reader's volume of interest (VOI). Our FTV reproduces the published UCSF FTV exactly (Spearman 1.000 at T0, 0.997 at T3; n = 380) [tier1_gate].
2. Recompute PE (first post-contrast vs pre) and SER (early vs late) from the DCE phases.
3. Register T0 → T3 (ANTs SyNRA on the early phase, Mattes metric). Warped-VOI Dice median 0.71; residual T3 FTV inside the bed 53% vs 29% without registration.
4. **Tumour bed** = expert T0 mask warped to T3 and dilated 5 mm. Bed features: residual FTV in the bed, its fraction of T0 FTV, PE / SER / washout in the bed, share of T3 FTV inside the bed.
5. MAMA-MIA nnU-Net at T0 and T3 (held-out fold per patient) for the segmentation-shift study and baseline B4.
6. 96³ × 1 mm crops (T0 warped into T3 space, T3, masks) for the deep models.

### 3.2 Models
- **Baselines** (L2 logistic unless stated): B0 clinical (subtype, age, MammaPrint, arm); B1 FTV at T3 (± change); B2 published-style multi-feature (FTV, diameter, sphericity, BPE proxy at T0/T3 + change + subtype); B3 radiomics (L1 logistic on 120 first-order + GLCM features of PE / SER in the bed); B4 nnU-Net T3 volumes + clinical; B5 3D ResNet-18 on T3.
- **ANCHOR-tab** = B2 + bed features; **ANCHOR-tab-core** = ANCHOR-tab without the three features whose definitions depend on site-specific breast-tissue masks (BPE proxy at T0 / T3, bed enhancement fraction), pre-specified before the I-SPY 1 unlock.
- **Siamese 3D CNN**: shared ResNet-18 encoder on T0 and T3 crops (pre / early / late) with the bed as a 4th channel; head on [f₃, f₃ − f₀]; 5-seed ensemble.
- **ANCHOR (fused, primary)**: logistic stacker on [logit(ANCHOR-tab-core), logit(Siamese)], pre-specified before the Siamese results existed; frozen at tag `tier3-freeze`.

### 3.3 Certified rule-out
Scores s = P(residual disease). A patient is *cleared* if s < λ. With n₁ residual-disease calibration patients, CRC (Angelopoulos et al. 2024) chooses the largest λ with (n₁·FNR̂(λ) + 1)/(n₁ + 1) ≤ α, which guarantees E[FNR] ≤ α for a new exchangeable patient. Variants: per-subtype (Mondrian) thresholds and a high-probability version (Neyman–Pearson umbrella, Tong 2018†). Thresholds come from the calibration split only; the test split was scored by one logged script at tier gates; I-SPY 1 labels were opened once, after the model freeze [test_access_log]. Deferral: a patient is deferred when the 5 ensemble seeds fall on both sides of λ, or (extension C1) when the registration QC fails.

### 3.4 Evaluation
AUROC with patient-level bootstrap CIs, DeLong tests, Clopper–Pearson CIs for observed FNR, % of pCR patients cleared ("yield"), NPV, decision curves, subgroup forest plots; variance over 100–200 random re-splits.

## 4. Results

### 4.1 Baselines reproduce the literature [tier1_gate, tier1_baselines]
| Model | Train CV AUROC | Cal AUROC | Test AUROC (95% CI) | Published |
|---|---|---|---|---|
| B1 FTV at T3 | 0.682 | 0.662 | 0.717 (0.635–0.790) | 0.70 |
| B2 multi-feature + subtype | 0.737 | 0.734 | 0.784 (0.715–0.848) | 0.81 |

The single strongest feature is residual FTV inside the tumour bed (AUROC 0.726, vs 0.684 for T3 FTV).

### 4.2 Segmentation shift (N3) [tier1_baselines]
The MAMA-MIA nnU-Net segments the pre-treatment tumour well (T0 Dice vs expert 0.86), but at T3 it outputs a non-empty "tumour" in **91% of pCR patients** (n = 234; median 3.7 mL) and its Dice with the UCSF residual FTV is 0.009. A segmentation-first pipeline (B4) reaches only CV AUROC 0.700 and clears 25% of pCR patients at α = 10%. This motivates measuring enhancement inside the carried-forward bed instead of segmenting the post-NAC scan.

### 4.3 Certified rule-out and the ANCHOR model [tier2_gate, tier3_gate, tier3_ablation]
| Model (α = 10%, cal half-splits) | Mean FNR | % of pCR cleared |
|---|---|---|
| B0 clinical | 0.093 | 32% |
| B2 multi-feature | 0.092 | 29% |
| ANCHOR-tab-core | 0.098 | 34% |
| Siamese deep only | 0.094 | 19% |
| **ANCHOR (fused)** | 0.097 | 33% |

- The guarantee holds for every model (mean FNR ≤ α). A conventional Youden cut-off on the fused model would miss 31% of residual cancers.
- Fusion raises AUROC (cal 0.786 vs B2 0.734, DeLong p = 0.040) but not yield over ANCHOR-tab-core: the deep branch separates the middle of the score range, not the low-risk tail. The pre-registered "good" criterion (beat B2 in TN *and* HER2+) was not met (TN +6 points, HER2+ −4, intervals include 0), consistent with LIMA.
- On the I-SPY 2 test split: ANCHOR (fused) AUROC 0.846, FNR 0.052 (0.019–0.110), 32% of pCR cleared, NPV 0.76 [tier4_final].

### 4.4 External validation on I-SPY 1 (N4) [tier4_external, tier4_final]
| Model (thresholds from I-SPY 2 cal, α = 10%) | AUROC | Observed FNR (95% CI) | % of pCR cleared | Guarantee |
|---|---|---|---|---|
| **ANCHOR (fused)** | 0.847 | **0.098 (0.043–0.183)** | 60% | held |
| ANCHOR-tab-core | 0.835 | 0.122 (0.060–0.213) | 70% | held |
| ANCHOR-tab (with BPE) | 0.819 | 0.220 (0.136–0.325) | 70% | broken |
| B2 (with BPE) | 0.792 | 0.232 (0.146–0.338) | 63% | broken |
| B1 FTV | 0.719 | 0.341 (0.240–0.454) | 63% | broken |

![Forest plot](../reports/fig_forest.png)

- The pre-registered primary claim held under a change of era, protocol and prevalence.
- Errors concentrate where pCR is common: FNR 0.14–0.50 in TN and HR−/HER2+ subgroups (wide CIs), ≈ 0 in HR+/HER2−.
- FNR is not the cleared patient's risk: NPV was 0.69 on I-SPY 1. Decision curves show no model beats "operate on all" at 2–10% risk thresholds ([fig_dca](../reports/fig_dca.png)).

## 5. Deployment, pathway and failure analyses (extensions)

| Question | Answer | Source |
|---|---|---|
| How many labelled local patients re-certify a broken threshold? | Local-only CRC brings the BPE models from FNR 0.22–0.23 to 0.06–0.07 at m = 20 and 0.08–0.09 at m = 30, clearing 32–40% of pCR patients; pooling with I-SPY 2 does not repair them; label-free covariate-shift weighting is safe but clears 13–23% | [a1_summary] |
| Can a site detect a broken guarantee? | An anytime-valid e-process alarms on the broken models after a median 66–75 patients and on ANCHOR in only 2% of orderings; naive repeated testing over-alarms (22% at FNR = α) | [a1_summary] |
| Can the guarantee hold per subtype? | Only with an enlarged calibration set (train OOF) and at a large yield cost (14% vs 43% of pCR cleared); it does not transfer | [a3_summary] |
| Can we certify the share of cleared patients with cancer (1 − NPV)? | Conformal selection does so within a cohort, but NPV ≥ 0.85–0.90 is reached for only 4–9% of pCR patients, and the control breaks under shift | [a4_summary] |
| What happens with biopsy? | ANCHOR triage + core biopsy (50%): pathway miss rate 2–4% with 13–21 biopsies / 100 patients sparing 10–15 surgeries; biopsy alone misses 50%; an OPTIMIST-style size/SER rule is unsafe (11–20%) | [a5_summary] |
| Could a label-free screen have found the bad features? | A marginal-shift screen keeps the guarantee but does not flag the BPE means and costs yield (43% vs 70%); the failure came from features whose meaning changes with the site mask | [a6_summary] |
| Does registration failure cause misses? | Deferring patients with warped-VOI Dice < 0.1 removes 2 of 8 I-SPY 1 misses (FNR 0.098 → 0.073) at the cost of one pCR patient | [c1_summary] |
| Is protection even across scanners? | No: inside I-SPY 2, FNR 0.06 on GE but 0.14–0.15 on Siemens / Philips | [c3_summary] |
| How bad are the misses? | 6 of 8 cleared residual cases on I-SPY 1 are RCB II–III and 4 relapsed; cleared patients do not have better RFS (65% vs 72% at 5 years) | [c5_summary] |
| Does training for the decision help? | A tail-focused pairwise loss for the fusion layer gives no robust gain over log-loss | [a2_summary] |

![Recertification](../reports/fig_a1_recertify.png)

## 6. Four-visit study (T0 → T1 → T2 → T3) — *in progress*

*Placeholder.* 815 patients have all four visits (T1 ≈ 3 weeks: 850; T2 ≈ 12 weeks: 826). `anchor.longitudinal` computes per-visit FTV / kinetics, chained registration (T0 → T1 → T2 → T3) vs direct T0 → T3, a bed at every visit, consecutive-visit change (persistence, new enhancement, centroid shift, PE parametric response) and shrinkage-pattern features (radial position of residual enhancement relative to the original tumour, convex-hull ratio, dispersion), plus nnU-Net at T1 / T2. Pilot: T0/T3 features identical to the frozen pipeline; chained vs direct bed Dice 0.91. Planned analyses: B1 trajectory phenotypes, B2 shrinkage patterns among wrongly cleared patients, B3 segmentation-shift curve across visits, B4 staged certification (certify at T2, otherwise wait for T3).

## 7. Discussion

- **What works.** A finite-sample miss-rate guarantee is cheap to add to any score, transferred to an older external cohort for the transportable model, and can be re-certified and monitored at a new site with tens of patients.
- **What does not.** Imaging improvements change AUROC more than the certified yield; the low-risk tail is limited by residue that T3 DCE cannot see (6 / 14 misses had no enhancement at T3). Guarantees do not hold within small subgroups (HER2+, non-GE scanners), and the share of cleared patients with residual disease stays ≈ 25–35%.
- **Clinical reading.** The defensible use is triage: MRI selects patients for a targeted biopsy, and omission requires both to be negative. The misses are clinically meaningful (RCB II–III, frequent relapse), so a biopsy step is essential.
- **Limitations.** Retrospective trial data; one external cohort from the same trial network; I-SPY 2 test split accessed four times at gates; small subgroups; pCR includes nodal status that a breast ROI cannot see; MNJ (Indian) data were not available.

## 8. Conclusion

ANCHOR shows that a certified rule-out of residual disease after NAC can be built from public MRI data and that its guarantee can survive a cohort change when features are transportable. It is a triage rule, not an omission rule; local recertification, monitoring and biopsy are what make it deployable.

## References (to finalise)

- Angelopoulos AN et al. Conformal risk control. ICLR 2024.
- Basik M et al. NRG-BR005. JAMA Surg 2025. doi:10.1001/jamasurg.2025.1072
- Han et al. Tumour-preserving longitudinal registration. Radiology: AI 2026;8(4):e250789. doi:10.1148/ryai.250789
- Hylton NM et al. I-SPY 1 MRI volume and RFS. Radiology 2016. doi:10.1148/radiol.2015150013
- Janse MHA et al. LIMA. Eur Radiol 2025. doi:10.1007/s00330-025-11801-z
- Jin Y, Candès EJ. Selection by prediction with conformal p-values. JMLR 2023.†
- Jing et al. ConvLSTM for pCR, I-SPY 2. Med Phys 2024. doi:10.1002/mp.17451
- Li W et al. Multi-feature MRI model, I-SPY 2. npj Breast Cancer 2020. doi:10.1038/s41523-020-00203-7
- Onishi N et al. Longitudinal FTV, I-SPY 2. Radiol Imaging Cancer 2023. doi:10.1148/rycan.220126
- Pfob A et al. Intelligent vacuum-assisted biopsy. J Clin Oncol 2022. doi:10.1200/JCO.21.02439
- van Loevezijn AA et al. MICRA. Ann Surg Oncol 2020. doi:10.1245/s10434-020-09273-0
- OPTIMIST retrospective. EJSO 2026. doi:10.1016/j.ejso.2026.112030
- Garrucho L et al. MAMA-MIA. Sci Data 2025.†
- Cortazar P et al. CTNeoBC. Lancet 2014.†; Tong X et al. Neyman–Pearson umbrella. Sci Adv 2018.†; Tibshirani RJ et al. Conformal prediction under covariate shift. NeurIPS 2019.†
