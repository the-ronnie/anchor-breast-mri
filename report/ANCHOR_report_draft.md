# Certified rule-out of residual breast cancer after neoadjuvant chemotherapy from longitudinal DCE-MRI

*Draft v1 (19 Oct 2026). Topics in AI for Healthcare, IIIT Hyderabad; clinical partner MNJ Institute of Oncology. Authors: Ekansh Goyal, Rohan Agarwal.*

> **Superseded (21 Oct 2026):** the final report is `report/ANCHOR_report.pdf`, built from `report/latex/anchor_report.tex`, which is now the master copy. This Markdown file is the earlier working draft.
>
> **Drafting notes.**
> - Every number is taken from a committed file in `reports/`, cited in brackets.
> - All round-5 results are filled in (H1 20 Oct, H4 21 Oct).
> - The course format and length are not known yet; this draft targets about 12–15 pages plus appendix and will be cut to the required length.
> - References checked 19 Oct; Hylton 2012 AUC checked 21 Oct (0.70 is the early-treatment volume, footnoted).

## Abstract

**Background.** After neoadjuvant chemotherapy (NAC), many breast-cancer patients have no residual invasive cancer (pathological complete response, pCR): 34% in I-SPY 2, and 30–50% in triple-negative (TN) and HER2-positive disease. Yet all of them undergo surgery. MRI has not been accurate enough to replace surgery, and accuracy metrics such as AUROC do not say how many cancers a decision rule would miss.

**Question.** Can MRI select patients for a biopsy work-up with a *guaranteed* cap on the share of residual cancers that are missed?

**Methods.** We built ANCHOR on 865 public I-SPY 2 patients.
- The pre-treatment (T0) MRI is registered to the pre-surgery (T3) MRI, and the expert T0 tumour outline is carried forward as a *tumour bed*.
- Residual enhancement and kinetics are measured inside the bed, and a Siamese 3D CNN compares T0 and T3.
- The fused score is thresholded by conformal risk control (CRC), so that the expected false-negative rate (FNR) is at most α = 10%.

**Results.**
- On the held-out I-SPY 2 test split, ANCHOR missed 5.2% of residual cancers and cleared 32% of pCR patients (AUROC 0.846).
- The guarantee held in a pre-registered one-shot external test on I-SPY 1 (FNR 0.098, 95% CI 0.043–0.183; 60% of pCR cleared), on NACT-Pilot (0/41 missed), and on average over 200 random re-splits.
- A standard Youden cut-off would have missed 31% of cancers.
- A pretrained tumour segmenter marked "tumour" in 90–93% of pCR patients after treatment, which motivates the tumour bed.
- The pipeline also runs fully automatically: with the nnU-Net T0 outline instead of the expert one, the guarantee and yield were unchanged (cal 32% vs 33% of pCR cleared; I-SPY 1 8/82 missed either way).
- At matched yield, ANCHOR missed as many cancers as the radiologist's "complete response" call. Requiring both to agree missed 2 of 82 (NPV 0.82).
- A local site can re-certify a broken threshold with about 30 labelled patients, correct for its subtype mix without labels, and monitor the guarantee online.
- The rule also certifies some pCR patients at 12 weeks, and it works on an abbreviated (no late phase) protocol.
- Image models (CNNs, four-visit models, pretraining) raised AUROC but never the certified yield. Protection is weaker in TN / HER2+ disease and on non-GE scanners. NPV stays near 0.7.

**Conclusion.** ANCHOR is a certified *triage to biopsy*, not an omission rule.

## 1. Introduction

**Clinical problem.**
- pCR (ypT0/is ypN0) after NAC carries much better event-free and overall survival (CTNeoBC, Cortazar 2014).
- Surgery-omission trials select candidates with imaging and confirm with image-guided biopsy (Kuerer 2022, MICRA, RESPONDER, NRG-BR005).
- Biopsy sensitivity for residual disease ranges from about 50% (NRG-BR005, Basik 2025) to about 95% (intelligent vacuum-assisted biopsy, Pfob 2022).

**The gap.**
- MRI response models reach AUROC 0.70–0.81 (Hylton 2012, early-treatment volume; Li 2020, four visits).
- Deep radiomics did not beat volume + subtype in the multicentre LIMA study (Janse 2025).
- None of these reports how many residual cancers a decision rule would miss, or whether that number survives a change of hospital. A rule-out needs a miss-rate guarantee, not an AUROC.

**Our framing.** Treat the model as a rule-out. Clear a patient only if residual disease can be excluded at a pre-set miss rate α, with a finite-sample guarantee. Then test whether the guarantee survives:
- new cohorts;
- subgroups;
- scanners;
- acquisition shifts.

**Contributions.**
1. A certified rule-out of residual disease after NAC, built on public data. We validated it on three cohorts and over repeated re-splits, with pre-registration and a logged test-access trail.
2. A tumour-bed approach (the T0 outline carried to T3), motivated by the finding that pre-treatment segmenters fail after NAC (90–93% false "tumour" in pCR patients across four visits).
3. A deployment toolkit, each part evaluated:
   - local recertification and online monitoring;
   - a label-free transportability screen and subtype-mix correction;
   - registration-QC deferral;
   - staged certification at 12 weeks;
   - a biopsy-pathway model.
4. An honest map of the limits:
   - where the guarantee is weak (subtype, vendor, mix);
   - what does not help (image models, trajectory features, decision-focused training);
   - how ANCHOR compares with the radiologist.

## 2. Related work

**MRI response assessment after NAC.**
- Functional tumour volume (FTV) on DCE-MRI was the I-SPY imaging biomarker. In ACRIN 6657 / I-SPY 1, MRI volume and its change predicted response better than clinical examination (Hylton 2012) and were associated with recurrence-free survival (Hylton 2016).
- In I-SPY 2, a multi-feature model (FTV, longest diameter, sphericity, background enhancement at several visits, with subtype) reached AUC 0.81 in repeated cross-validation (Li 2020). Longitudinal FTV improves prediction early in treatment (Onishi 2023).
- Deep models (e.g. a ConvLSTM on I-SPY 2, Jing 2024) and the multicentre LIMA study (Janse 2025) found that image-derived deep features add little beyond volume and subtype.
- These works report discrimination (AUC), not the miss rate of a decision rule, and do not test whether a decision threshold transfers across cohorts.

**Segmenting the tumour after treatment.** MAMA-MIA (Garrucho 2025) released 1,506 expert-segmented pre-treatment DCE-MRI cases from four TCIA collections (including I-SPY 1, I-SPY 2 and NACT-Pilot) and an nnU-Net baseline. Segmenters trained this way see untreated tumours; their behaviour after treatment, where pathology may find no tumour at all, had not been quantified (§5.2).

**Surgery omission and biopsy.**
- pCR (ypT0/is ypN0) carries better event-free and overall survival, most strongly in TN and HER2+ disease (CTNeoBC pooled analysis, Cortazar 2014), although that analysis could not validate pCR as a trial-level surrogate.
- Omission trials select candidates with imaging and confirm pCR with image-guided vacuum-assisted biopsy:
  - a single-arm phase 2 trial in TN / HER2+ exceptional responders (Kuerer 2022) found no breast recurrence in 31 biopsy-confirmed pCR patients;
  - RESPONDER (Heil 2018 protocol), MICRA (van Loevezijn 2020) and NRG-BR005 (Basik 2025) measured biopsy accuracy, with false-negative rates ranging from about 50% down to about 5% with intelligent vacuum-assisted biopsy (Pfob 2022).
- An MRI rule-out with a known miss rate is the natural first stage of such a pathway.

**Distribution-free guarantees.**
- Conformal risk control bounds the expected value of any monotone loss, here the FNR, from a calibration set, with no model assumptions (Angelopoulos 2024).
- High-probability (Neyman–Pearson) versions bound the error with a chosen confidence (Tong 2018).
- Weighted conformal prediction handles covariate shift when the likelihood ratio is known or estimable from unlabelled data (Tibshirani 2019).
- Conformal selection controls the false-discovery proportion among selected units, here the false-omission rate among cleared patients (Jin & Candès 2023).
- To our knowledge these tools have not been applied, validated externally and stress-tested for post-NAC rule-out of residual breast cancer.

## 3. Data

![Cohort flow](../reports/fig_consort.png)

**Development: I-SPY 2 + ACRIN-6698** (TCIA / NCI Imaging Data Commons) [DATA_CARD].
- 985 patients in Imaging Cohort 1 → 870 with a T3 MRI → **865 eligible**: UCSF analysis masks at T0 and T3, pCR known (34% pCR).
- Subtypes: HR+/HER2− 340 (pCR 17%), HR+/HER2+ 139 (37%), HR−/HER2+ 73 (67%), TN 313 (43%).
- Frozen split v1 (seed 2026, stratified by subtype × pCR): 517 train (5 CV folds) / 173 calibration / 175 test.
- Four MRI visits (T0 baseline, T1 ≈ 3 weeks, T2 ≈ 12 weeks, T3 pre-surgery): T1 available for 850, T2 for 826, all four for 815.
- 13 treatment arms (e.g. immunotherapy 64, HER2-targeted 257, PARP + platinum 62).

**Expert T0 masks and segmenter:** MAMA-MIA (Garrucho 2025; 864 / 865 patients linked; nnU-Net held-out folds).

**External 1: I-SPY 1** (ACRIN 6657) [tier4_preregistration, tier4_external].
- 222 → 121 with T0 and T3 DCE + FTV segmentation → **112 labelled** (82 residual, 30 pCR).
- An older era with 3–6-phase DCE (I-SPY 2 has 6–8) and site-specific FTV thresholds.
- RCB class, recurrence-free survival (RFS) and the radiologist's longest diameter at every visit are available.

**External 2: Breast-MRI-NACT-Pilot** (UCSF) [e2_summary]: 64 imaged, **46 labelled** with ≥ 3 DCE phases (41 residual, 5 pCR); 2–4 visits.

**Diffusion: ACRIN-6698 subset** with ADC maps: 231 patients [c6_d3_summary].

**Label.** Positive class = residual disease (non-pCR). Scanners at the pre-surgery scan: I-SPY 2 GE 556 / Siemens 213 / Philips 98; I-SPY 1 GE 76 / Siemens 26 / Philips 10 [c3_summary].

## 4. Methods

### 4.1 Imaging pipeline (frozen, `src/anchor/pipeline.py`)
1. **Decode the masks.** Decode the UCSF VOLSER analysis mask into the FTV and the reader's volume of interest (VOI). Our FTV reproduces the published UCSF FTV (Spearman 1.000 at T0, 0.997 at T3) [tier1_gate].
2. **Recompute PE and SER** from the DCE phases.
3. **Register T0 → T3** (ANTs SyNRA on the early phase). QC = Dice of the warped T0 VOI with the T3 VOI.
4. **Build the tumour bed:** the expert T0 mask warped to T3 and dilated 5 mm.
   - Bed features: residual FTV in the bed and its fraction of T0 FTV; PE / SER / washout in the bed; the share of T3 FTV inside the bed.
5. **Run nnU-Net** (MAMA-MIA, held-out fold) at T0 and T3. It is used for the segmentation-shift study and baseline B4.
6. **Make crops:** 96³ × 1 mm (T0 warped into T3 space, T3, masks) for the deep models.
7. **Four-visit pipeline** (`src/anchor/longitudinal.py`):
   - per-visit features, chained registration and a bed at every visit;
   - consecutive-visit change features (persistence, new enhancement, radial position);
   - 64³ × 1.5 mm crops.

   It ran on 865 / 121 / 64 patients (I-SPY 2 / I-SPY 1 / NACT) with 0 errors and identical shared T0 / T3 features.

![Pipeline](figures/fig_pipeline.png)

*Figure: the pipeline on one real I-SPY 2 patient (all panels are saved pipeline outputs; panel 5 is an occlusion map, X5b; `scripts/fig_pipeline.py`).*

### 4.2 Models
**Baselines** (L2 logistic unless stated):
- B0 clinical;
- B1 FTV at T3 (± change);
- B2 published-style multi-feature (FTV, longest diameter, sphericity, BPE proxy at T0 / T3 + change + subtype; our T0 / T3 re-implementation of Li 2020);
- B3 radiomics (L1);
- B4 nnU-Net T3 volumes;
- B5 3D ResNet-18 on T3.

**ANCHOR-tab** = B2 + bed features. **ANCHOR-tab-core** drops three features whose definitions depend on site-specific breast-tissue masks (BPE proxy at T0 / T3, bed enhancement fraction). This was pre-specified before the I-SPY 1 unlock.

**Siamese 3D CNN:** a shared ResNet-18 encoder on T0 and T3 crops (pre / early / late) with the bed as a 4th channel; the head reads [f₃, f₃ − f₀]; a 5-seed ensemble.

**ANCHOR (fused, primary):** a logistic stacker on [logit(tab-core), logit(Siamese)] (coefficients 0.87 / 0.27). It was pre-specified before the Siamese results existed and frozen at tag `tier3-freeze`.

**Later variants** (none replaced the frozen model):
- ANCHOR v2 (+ 7 trajectory features; pre-registered);
- a four-visit CNN (B5);
- a MedicalNet-initialised CNN (X6);
- an abbreviated-protocol ANCHOR without the late phase (P4);
- a decision-focused loss (A2);
- subtype-specific models (A7).

### 4.3 Certified rule-out
- **Basic rule.** Score s = P(residual disease); a patient is *cleared* if s < λ. With n₁ residual-disease calibration patients, CRC (Angelopoulos 2024) picks the largest λ with (n₁·FNR̂(λ) + 1)/(n₁ + 1) ≤ α. This guarantees E[FNR] ≤ α for a new exchangeable patient, on average over calibration draws.
- **High-probability and three-way rules.** A Neyman–Pearson / LTT high-probability version, and a three-way clear / defer / surgery decision with a joint guarantee [a8_summary].
- **Group-conditional (Mondrian)** thresholds by subtype and vendor [a3_summary, c3_summary].
- **Weighted CRC under covariate shift**, with label-free domain weights [a1_summary], and **subtype-mix-weighted / mix-robust CRC** using only the target hospital's receptor-status mix [s2_summary].
- **Local recertification** with m labelled local patients, and an **anytime-valid e-process monitor** that detects a broken guarantee online [a1_summary].
- **Conformal selection** to control the false-omission rate (1 − NPV) among cleared patients [a4_summary].
- **Deferral rules:** seed disagreement across λ; registration QC (warped-VOI Dice < 0.1) [c1_summary, c6_d3_summary].
- **Staged certification:** a joint one-parameter rule clears at T2 if s₂ < λ − δ, otherwise at T3 if s₃ < λ. CRC on the combined miss indicator controls the total FNR without a union bound [b_summary].

### 4.4 Evaluation protocol
- **Metrics:** AUROC (patient bootstrap CIs, DeLong); observed FNR with Clopper–Pearson CIs; % of pCR patients cleared ("yield"); NPV; decision curves; calibration slope / intercept [f1_summary].
- **Calibration-set estimates:** 200 random calibration half-splits.
- **Test-access discipline:**
  - Thresholds come from the calibration split only.
  - The test split is scored by logged scripts at gates.
  - External labels are opened once after a written pre-registration (Tier 4, E2, v2, S2, G7, E9, N10, round 5).
  - Every outcome access is in `reports/test_access_log.csv` (29 entries by 21 Oct).
- **Re-split evaluation** (E9): 200 random 517 / 173 / 175 re-splits of all 865 I-SPY 2 patients with refitting, because single-split yield comparisons proved unreliable (§5.9).
- **How we label I-SPY 1 results.** I-SPY 1 labels were unlocked once (Tier 4) and later reused in descriptive analyses. Only the Tier 4 one-shot test and NACT-Pilot (E2, G7) are clean external tests, and every other I-SPY 1 number is labelled descriptive.

## 5. Results

### 5.1 Baselines reproduce the literature [tier1_gate, tier1_baselines]
| Model | Train CV AUROC | Cal AUROC | Test AUROC (95% CI) | Published |
|---|---|---|---|---|
| B1 FTV at T3 | 0.682 | 0.662 | 0.717 (0.635–0.790) | 0.70 (Hylton 2012)† |
| B2 multi-feature + subtype | 0.737 | 0.734 | 0.784 (0.715–0.848) | 0.81 (Li 2020)* |

† Hylton et al. report AUC 0.70 for MRI volume at the *early-treatment* examination (I-SPY 1); the pre-surgery value is not stated in the abstract, so this is a reference point, not a like-for-like comparison.

\* Li et al. used baseline values plus changes at all four visits, 384 complete-data patients, contralateral-breast BPE and repeated cross-validation. Our re-implementation uses T0 and T3 only, on all 865 patients.

The single best feature is residual FTV inside the tumour bed (AUROC 0.726, vs 0.684 for T3 FTV).

### 5.2 Pre-treatment segmenters fail after chemotherapy [tier1_baselines, b_summary]

![Segmentation shift across visits](../reports/fig_b3_segshift.png)

- The MAMA-MIA nnU-Net segments the untreated tumour well (T0 Dice vs expert 0.86).
- After treatment it keeps reporting "tumour" where pathology later found none:
  - in 100% → 96% → 93% → 90% of pCR patients at T0 → T1 → T2 → T3;
  - while its Dice with the actual enhancing tissue collapses from 0.64 to 0.49, 0.08 and 0.008.
- A segmentation-first rule (B4) clears only 25% of pCR patients at α = 10%.
- We therefore measure enhancement inside the carried-forward tumour bed.
- **Training on post-treatment scans does not fix it (H4, pre-registered)** [h4_summary]. An nnU-Net trained on the 517 I-SPY 2 training T3 scans, with the trial's T3 FTV as label, still called "tumour" in 95% of cal pCR patients (MAMA-MIA: 93%). As a rule-out score its volume cleared 12% of pCR patients, against 17% for the bed residue alone and 33% for ANCHOR. The reason is the label: the trial's own T3 FTV exceeds 0.1 mL in 66% of pCR patients, because enhancing tissue remains whether or not cancer does. Training was not fully converged (250 of nnU-Net's default 1000 epochs), but endpoint 1 is bounded by the label.

### 5.3 The certified rule-out on I-SPY 2 [tier2_gate, tier3_gate, tier3_ablation]
| Model (α = 10%, cal half-splits) | Cal AUROC | Mean FNR | % of pCR cleared |
|---|---|---|---|
| B0 clinical | 0.704 | 0.093 | 32% |
| B2 multi-feature | 0.734 | 0.092 | 29% |
| ANCHOR-tab-core | 0.774 | 0.098 | 34% |
| Siamese CNN only | 0.708 | 0.094 | 19% |
| **ANCHOR (fused)** | **0.786** | 0.097 | 33% |

- **The guarantee holds for every model.** A conventional Youden cut-off on the fused model would miss **31%** of residual cancers (vs 8.8% for CRC at α = 10%).
- **Fusion raises AUROC but not yield.** Cal AUROC is 0.786 vs B2 0.734 (DeLong p = 0.040), with no yield gain over tab-core. The pre-registered "good" criterion (beat B2 in TN *and* HER2+) was not met.
- **Test split (n = 175):** AUROC 0.846, FNR 0.052 (0.019–0.110), 32% of pCR cleared, NPV 0.76 [tier4_final].

### 5.4 External validation [tier4_external, e2_summary, g7_summary]

![Evidence](figures/fig_evidence.png)

*Figure: the certified miss rate across all evidence (single cohorts with 95% CIs; re-splits with 2.5–97.5 percentiles) against α = 0.10, and two comparators that are not certified or broke (`scripts/fig_evidence.py`).*

| Cohort (thresholds from I-SPY 2 cal, α = 10%) | AUROC | Missed / residual = FNR (95% CI) | % of pCR cleared | Guarantee |
|---|---|---|---|---|
| I-SPY 1, **ANCHOR (fused)**, pre-registered one-shot | 0.847 | 8/82 = **0.098 (0.043–0.183)** | 60% | held |
| I-SPY 1, ANCHOR-tab-core | 0.835 | 0.122 (0.060–0.213) | 70% | held |
| I-SPY 1, ANCHOR-tab (with BPE) | 0.819 | 0.220 (0.136–0.325) | 70% | broken |
| I-SPY 1, B2 (with BPE) | 0.792 | 0.232 (0.146–0.338) | 63% | broken |
| NACT-Pilot, ANCHOR (fused), pre-registered | – | 0/41 = **0.000 (0–0.086)** | 1/5 | held |
| NACT-Pilot, ANCHOR v2, pre-registered | – | 1/41 = 0.024 (0.001–0.129) | 3/5 | held |

![Forest plot](../reports/fig_forest.png)

- **The guarantee held under changes of era, protocol and prevalence for the transportable model.** Models with a site-dependent BPE feature broke it.
- **Errors concentrate where pCR is common:** I-SPY 1 FNR 0.14–0.50 in TN and HR−/HER2+ (wide CIs), about 0 in HR+/HER2−.
- **NPV was 0.69 on I-SPY 1.** Decision curves show no model beats "operate on all" at 2–10% risk thresholds ([fig_dca](../reports/fig_dca.png)).
- **Only up to α = 10%.** On I-SPY 1 the external guarantee holds up to the pre-specified α = 10% but not above: FNR 0.159 at α = 0.12 and 0.329 at α = 0.20 ([fig_f1_alpha](../reports/fig_f1_alpha.png)) [f1_summary].
- **Calibration.** Both models are under-confident (slope 1.3–1.7). The score is a ranking for the certified rule, not an absolute risk ([fig_f1_calibration](../reports/fig_f1_calibration.png)).

### 5.5 Against the radiologist [r1_summary] (I-SPY 1, descriptive)
| Rule | Missed / residual | pCR cleared | NPV |
|---|---|---|---|
| Radiologic complete response (pre-surgery diameter = 0) | 6/82 | 45% | 0.68 |
| ANCHOR, threshold matched to the radiologist's yield | 6/82 | 45% | 0.68 |
| ANCHOR, certified (α = 10%) | 8/82 | 59% | 0.68 |
| **Both clear** | **2/82** | 31% | **0.82** |

- **ANCHOR performs at the radiologist's level automatically,** with a threshold fixed in advance on another cohort.
- **They make different errors,** so requiring both to agree misses only 2 of 82 residual cancers. That rule clears a subset of ANCHOR's patients, so it inherits ANCHOR's guarantee.
- **Mid-treatment, volume beats diameter:** automated volume change predicts residual disease better than the radiologist's diameter change (AUROC 0.70 vs 0.63 at T1; 0.76 vs 0.64 at T2).

### 5.6 Where the guarantee is weaker [a3_summary, c3_summary, e3_c3b_summary, s2_summary, f1_summary, x8_summary, p4_abbreviated, x6_p4_summary, c2_summary]
- **Subtype.**
  - Over re-splits, the pooled threshold gives FNR 0.35 in HR−/HER2+ and 0.17 in TN, vs 0.02 in HR+/HER2−.
  - Per-subtype (Mondrian) thresholds restore control inside I-SPY 2 but clear only 14% of pCR patients and do not transfer to I-SPY 1.
  - No subgroup has enough residual cases for a precise FNR: an upper bound of 0.20 needs about 62, and 0.15 needs about 185.
- **Vendor and site.**
  - GE scanners are protected (FNR 0.05–0.06); Siemens / Philips are not (0.14–0.17), including when a vendor is held out entirely (E3).
  - The guarantee transfers across trial-site collections (0.063–0.082).
  - Label-free intensity harmonisation repairs the BPE breakage on I-SPY 1 but hurts NACT, so it is not a safe default.
- **Subtype mix** (pre-registered).
  - If the new population has more TN / HER2+ disease, the pooled threshold misses 11–12%.
  - Weighting the calibration by the hospital's receptor-status mix (no outcomes needed) restores ≤ 10% for at most 4 points of yield. This includes an illustrative Indian subtype mix.
  - The I-SPY 1 shortfall is *within* subtype: 3 of 6 HR−/HER2+ residual cancers are missed under every threshold.
- **Acquisition.**
  - Thirteen synthetic shifts (noise, slice blur, resolution, enhancement strength, late-phase timing, bias field) never break the guarantee: fused FNR ≤ 0.096.
  - Degraded images make ANCHOR *more* conservative. The only risky direction is an earlier late phase, through the SER / washout features.
  - Removing the late phase altogether (abbreviated protocol) keeps the calibration performance (AUROC 0.781, 34% cleared) and the external guarantee (I-SPY 1 8/82, NACT 0/41).
- **Tumour-bed margin:** 0–10 mm all keep the guarantee on I-SPY 1, clearing 31–38% of pCR patients.
- **Treatment arm and demographics** (pre-registered, 200 re-splits) [h2_h3_summary]:
  - Treatment class matters mostly through subtype. HER2-targeted arms have FNR 0.16 because they are HER2+ patients, and immunotherapy (a HER2-negative arm) was protected (0/33 held out).
  - **Women ≥ 60 are a new weak spot not explained by subtype** (FNR 0.16). H8 shows why: their residual cancers are smaller (bed residue 0.25 vs 0.52 mL) and their background enhancement lower, so ANCHOR scores them lower overall [h8_summary].
  - Weighting the calibration by the hospital's age mix (label-free, as for subtype) keeps the guarantee in older populations (pooled 0.104–0.108 → 0.093–0.095).
  - Asian patients show 0.17 on only 37 residual cases, partly because of more HER2-enriched disease.
  - No disparity for Black patients (0.07).

### 5.7 Deployment toolkit [a1_summary, a6_summary, c1_summary, c6_d3_summary, a4_summary, a5_summary, a8_summary, c5_summary]
| Question | Answer |
|---|---|
| How many labelled local patients re-certify a broken threshold? | Local CRC brings the BPE models from FNR 0.22–0.23 to 0.06–0.07 at m = 20 and 0.08–0.09 at m = 30, clearing 32–40% of pCR. Pooling with I-SPY 2 does not repair them; label-free weighting is safe but clears 13–23% |
| Can a site detect a broken guarantee? | An anytime-valid e-process alarms on the broken models after a median 66–75 patients, and on ANCHOR in only 2% of orderings. Naive repeated testing over-alarms (22%) |
| Can bad features be found without labels? | A marginal-shift screen keeps the guarantee but costs yield; the failure came from features whose definition changes with the site's masks |
| Does registration failure cause misses? | Deferring patients with warped-VOI Dice < 0.1 removes 2 of 8 I-SPY 1 misses (FNR 0.098 → 0.073) for one pCR patient |
| Is there a universal "unsure" signal? | No. Seed disagreement helps inside I-SPY 2, registration failure on I-SPY 1 |
| Can we certify 1 − NPV instead? | Within a cohort, conformal selection does; but NPV ≥ 0.85–0.90 is reachable for only 4–9% of pCR patients, and the control breaks under shift |
| What happens with a biopsy step? | ANCHOR triage + a 50%-sensitive core biopsy: pathway miss rate 2–4%, 13–21 biopsies per 100 patients, sparing 10–15 surgeries. Biopsy alone misses 50% |
| Clear / defer / surgery with a joint guarantee? | Valid (LTT). The high-probability rule transfers well (I-SPY 1 FNR 0.073); deferral adds little |
| How serious are the misses? | 6 of 8 cleared residual cancers on I-SPY 1 are RCB II–III and 4 relapsed. Cleared patients do not have better RFS ([fig_c5_rfs](../reports/fig_c5_rfs.png)) |
| Is the score prognostic? | No: HR 1.00 per SD for RFS (C 0.51), also within residual disease. RCB is prognostic (C 0.64) [h6_summary] |

![Recertification](../reports/fig_a1_recertify.png)

### 5.8 The four-visit study [b_summary, b5_summary, v2_summary, g7_summary, e9_summary, n10_summary]

![Trajectories](../reports/fig_b1_trajectories.png)

- **Trajectories.**
  - Median FTV falls about 40× in pCR patients and about 17× with residual disease; the gap opens at T1 in every subtype.
  - Four trajectory phenotypes have 9–46% pCR.
  - Wrongly cleared residual cancers kept more of their T2 enhancement at T3, in faint scattered foci.
- **Staged certification.** The joint rule certifies **18% of pCR patients already at 12 weeks** (calibration halves; 10% on the test split) at the same total FNR. It also worked on I-SPY 1 (23% at T2) and NACT-Pilot (1/41 missed). **Over 200 re-splits (pre-registered H3) it is robust:** total FNR 0.096, **10% of pCR patients certified at 12 weeks**, and no loss of total yield (−0.1 points) [h2_h3_summary].
- **ANCHOR v2** (pre-registered, frozen inputs + 7 trajectory features).
  - The guarantee held on the I-SPY 2 test split (FNR 0.061), on I-SPY 1 (0.134, CI includes 0.10) and on NACT-Pilot (1/41).
  - Its +10-point yield gain on the test split (42% vs 32%) is not significant (p = 0.21). Over 200 re-splits the trajectory features add only +0.6 points (E9). The extra I-SPY 1 misses were TN.
  - A pre-registered "new enhancement after early response" deferral flag, suggested by three of those misses, did not generalise (N10).
- **Four-visit CNN** (B5): no gain over its own T0 + T3 control; it transfers worse (I-SPY 1 AUROC 0.64).

### 5.9 A methodological lesson: single splits mislead [e9_summary]
- Over 200 re-splits of I-SPY 2, the certified yield of one fixed model ranges from about 23% to 52% of pCR cleared.
- The mean realised FNR equals α, but a single 175-patient test set exceeds α about half the time.
- Any single-split yield comparison (including v2's) is therefore weak evidence. We lead with guarantees, external tests and re-split averages.

### 5.10 What the models look at [x5_summary]

![Occlusion vs Grad-CAM](../reports/fig_x5b_occlusion.png)

- **Tabular model.** The certified yield comes from the tumour-bed and persistence features; size, shape and kinetics are redundant. Features that matter for the certified threshold are not those that matter for AUROC.
- **CNN.** Occlusion shows the score depends on the tumour bed: it holds 1–3% of the volume but 19–29% of the score's sensitivity, and for a flagged residual cancer the most important region sits on the residual enhancement [x5b_summary].
  - Blanking the whole bed raises the predicted risk only in patients ANCHOR clears (+0.06 to +0.16); a same-size control region has no effect.
  - **Grad-CAM was misleading:** at layer4 (16 mm cells, the size of the residual tumours) it disagreed with occlusion (ρ −0.12 to 0.28). We therefore show occlusion, not Grad-CAM.
- **Missed cancers look like responders to both branches,** consistent with 6 of 14 misses having no enhancing tissue at T3.

### 5.11 Negative results
Each of these was tested and is reported as negative:
- **Decision-focused training (A2):** no robust yield gain.
- **Subtype-specific models (A7):** they trade misses between subtypes and transfer worse.
- **MedicalNet pretraining (X6):** no gain (fused 0.784 vs 0.786).
- **Four-visit CNN (B5):** no gain.
- **Diffusion / ADC (D3):** no overall gain (TN 0.74 → 0.78).
- **Harmonisation (C3b):** not a safe default.
- **New-enhancement flag (N10):** did not generalise.
- **QIN-Breast as a third external cohort (E1):** unusable (no receptor status, no DCE masks).

Together with the learning curve (the tabular model saturates by about 200 patients [c7_summary]), this indicates that the limit is information the T3 DCE scan does not contain, not model capacity.

### 5.12 Automation: no expert outline needed
Does ANCHOR still work when the expert T0 outline is replaced by the automatic MAMA-MIA nnU-Net outline, so that no human draws anything? Pre-registered (H1) [h1_summary].
- **The automatic outline is close to the expert one:** median Dice 0.86 on I-SPY 2 (690 patients), 0.83 on I-SPY 1, 0.86 on NACT-Pilot; Dice < 0.3 in 4–12%.
- **Drop-in** (frozen models unchanged, threshold recalibrated on automatic cal scores): cal AUROC 0.792 vs 0.786, mean FNR 0.097 vs 0.097, 32% vs 33% of pCR cleared (200 cal halves).
- **Externally** the guarantee held: I-SPY 1 8/82 missed (FNR 0.098), identical to the expert pipeline; NACT-Pilot 2/41 (0.049; expert 0/41).
- Refitting the tab-core model on automatic features was no better (30% cleared).
- All three pre-registered criteria were met. Caveat: the nnU-Net was trained on the MAMA-MIA collections (out-of-fold per patient, but same sites), so at a new hospital its T0 outlines should be spot-checked.

## 6. Discussion
- **What works.**
  - A finite-sample miss-rate guarantee is cheap to add to any score.
  - It transferred to two external cohorts for the transportable model, and held on average across re-splits.
  - It can be re-certified, mix-corrected and monitored at a new site with tens of patients.
  - It survives realistic acquisition shifts and an abbreviated protocol.
- **What does not.**
  - Imaging improvements change AUROC more than the certified yield. The low-risk tail is limited by residue the T3 DCE scan cannot show.
  - Guarantees are weaker within small subgroups (TN, HER2+, non-GE scanners).
  - About 25–35% of cleared patients still have residual disease.
- **Clinical reading.**
  - The defensible use is triage: MRI selects patients for a targeted biopsy, and omission requires both to be negative.
  - The misses are clinically meaningful (RCB II–III, relapse).
  - Agreement of ANCHOR *and* the radiologist (NPV 0.82) is the strongest MRI-only rule we found and deserves prospective testing.
- **Statistical reading.** Single-split yield is noisy (23–52%); claims should rest on guarantees, re-split averages and pre-registered external tests.
- **Limitations.**
  - Retrospective trial data.
  - External cohorts from one trial network.
  - I-SPY 1 reused descriptively after its one-shot unlock.
  - The I-SPY 2 test split accessed at several gates (logged).
  - Small subgroups.
  - pCR includes nodal status that a breast ROI cannot see.
  - The automatic T0 outline was validated only on sites the segmenter had seen (out-of-fold patients) [h1_summary].
  - No MNJ (Indian) data.
  - No patient and public involvement and no inter-reader study.

## 7. Conclusion
A certified rule-out of residual disease after NAC can be built from public MRI data, and its miss-rate guarantee survives changes of cohort, protocol and acquisition when its features are transportable. It is a triage rule, not an omission rule. Local recertification, subtype-mix correction, monitoring, deferral and biopsy are what make it deployable.

## 8. Future work
- A post-treatment segmenter with a pCR-aware label (empty mask for pCR patients) or multi-phase input; H4 used the trial FTV as label, which is positive in most pCR patients.
- A validation protocol for a new hospital (MNJ): subtype-mix weighting before outcomes, recertification after about 30 local patients, online monitoring, an optional radiologist second reader, and about 62 residual cases for an upper bound of 0.20 ([h7_mnj_protocol.md](../reports/h7_mnj_protocol.md)).

## Appendix
- A. Test-access log (`reports/test_access_log.csv`).
- B. Pre-registrations: `reports/tier4_preregistration.md`, `e2_nact_preregistration.md`, `v2_preregistration.md`, `s2_preregistration.md`, `g7_preregistration.md`, `round4_preregistration.md`, `round5_preregistration.md`.
- C. TRIPOD+AI and CLAIM map (`reports/reporting_checklists.md`).
- D. Reproduction: README.md; every result has a script in `scripts/` and a summary in `reports/`.
- E. Demo: `app/anchor_demo.py` (9 real cases). ![Demo](figures/fig_demo.png) *Demo panels for the registration-failure case, rendered with the app's own functions (`scripts/fig_demo.py`).*

## References
- Angelopoulos AN, Bates S, Fisch A, Lei L, Schuster T. Conformal risk control. ICLR 2024.
- Basik M et al. NRG-BR005. JAMA Surg 2025. doi:10.1001/jamasurg.2025.1072
- Chen S, Ma K, Zheng Y. Med3D: transfer learning for 3D medical image analysis. arXiv:1904.00625, 2019. (MedicalNet; we used its 23-dataset ResNet-18 release.)
- Cortazar P et al. Pathological complete response and long-term clinical benefit in breast cancer: the CTNeoBC pooled analysis. Lancet 2014;384(9938):164–72. PMID 24529560.
- Garrucho L et al. A large-scale multicenter breast cancer DCE-MRI benchmark dataset with expert segmentations (MAMA-MIA). Sci Data 2025;12:453.
- Han et al. Tumour-preserving longitudinal registration. Radiology: AI 2026;8(4):e250789. doi:10.1148/ryai.250789
- Heil J et al. RESPONDER trial protocol: vacuum-assisted biopsy to diagnose pCR after NACT. BMC Cancer 2018. doi:10.1186/s12885-018-4760-4
- Hylton NM et al. Locally advanced breast cancer: MR imaging for prediction of response to neoadjuvant chemotherapy, results from ACRIN 6657/I-SPY TRIAL. Radiology 2012;263(3):663–72.
- Hylton NM et al. Neoadjuvant chemotherapy for breast cancer: functional tumor volume by MR imaging predicts recurrence-free survival (ACRIN 6657/I-SPY 1). Radiology 2016. doi:10.1148/radiol.2015150013
- Janse MHA et al. LIMA. Eur Radiol 2025. doi:10.1007/s00330-025-11801-z
- Jin Y, Candès EJ. Selection by prediction with conformal p-values. JMLR 2023;24(244):1–41.
- Jing et al. ConvLSTM for pCR, I-SPY 2. Med Phys 2024. doi:10.1002/mp.17451
- Jonnada PK et al. Prevalence of molecular subtypes of breast cancer in India: a systematic review and meta-analysis. Indian J Surg Oncol 2021. doi:10.1007/s13193-020-01253-w
- Kuerer HM et al. Eliminating breast surgery for invasive breast cancer in exceptional responders to neoadjuvant systemic therapy: a multicentre, single-arm, phase 2 trial. Lancet Oncol 2022. doi:10.1016/S1470-2045(22)00613-1
- Li W et al. Predicting breast cancer response to neoadjuvant treatment using multi-feature MRI: results from the I-SPY 2 TRIAL. npj Breast Cancer 2020;6:63. doi:10.1038/s41523-020-00203-7
- Onishi N et al. Longitudinal FTV, I-SPY 2. Radiol Imaging Cancer 2023. doi:10.1148/rycan.220126
- OPTIMIST retrospective. EJSO 2026. doi:10.1016/j.ejso.2026.112030
- Pfob A et al. Intelligent vacuum-assisted biopsy. J Clin Oncol 2022. doi:10.1200/JCO.21.02439
- Schmid P et al. Pembrolizumab for early triple-negative breast cancer (KEYNOTE-522). N Engl J Med 2020;382(9):810–21.
- Tibshirani RJ, Barber RF, Candès EJ, Ramdas A. Conformal prediction under covariate shift. NeurIPS 2019. arXiv:1904.06019
- Tong X, Feng Y, Li JJ. Neyman-Pearson classification algorithms and NP receiver operating characteristics. Sci Adv 2018. arXiv:1802.02557
- van Loevezijn AA et al. MICRA. Ann Surg Oncol 2020. doi:10.1245/s10434-020-09273-0
