# Project plan: ANCHOR, MRI rule-out of residual breast cancer after NAC (controlled miss rate)

Companion to the [final proposal](Final_Proposal_When_Can_Surgery_Be_Safely_Avoided.pdf). The detailed check and baseline recipes are in [PREFLIGHT_AND_BASELINES.md](history/PREFLIGHT_AND_BASELINES.md).

> **Status (16 Oct 2026).** Tiers 0–4 are complete (12–14 Oct). From 16 Oct all remaining work (Tier 5 extensions, the work packages in [FUTURE_WORK_REVIEW.md](FUTURE_WORK_REVIEW.md), writing track) is owned by Ekansh; owner letters in the tables below refer to the original split. Live status: [STATUS.md](STATUS.md). **MNJ data is not expected and nothing in the plan depends on it**: X14 / E3 are optional bonuses only; external evidence comes from public cohorts (I-SPY 1, then QIN-Breast / NACT-Pilot).

> **Note (11 Nov 2026).** This plan is the original (16 Oct) design. Several IDs were later reused for different experiments; `reports/INDEX.md` and `docs/STATUS.md` hold the final IDs and results (see the ID note in the index). Wording such as "guarantee" below is the original wording.

**How this plan is organised.** Work is split into **tiers**, not weeks.

- A tier starts only when its entry condition holds, and it ends at an explicit exit gate.
- Every tier leaves the project in a reportable state. If we stop after any tier, we still have an honest result. "What we can claim" says what that result is.
- Effort is given in person-days (pd) and GPU-hours so we can re-plan when something slips.

Owners: **E** = Ekansh (imaging path), **R** = Rohan (modelling path), **E+R** = both.

---

## Roadmap

```mermaid
flowchart LR
  T0["Tier 0<br/>Foundations and<br/>pre-flight checks"] --> T1["Tier 1<br/>Data pipeline and<br/>classical baselines"]
  T1 --> T2["Tier 2<br/>Certified rule-out (N1)<br/>+ segmentation shift (N3)"]
  T2 --> T3["Tier 3<br/>ANCHOR model (N2)<br/>+ deep baselines, ablations"]
  T2 --> T4["Tier 4<br/>External validation<br/>and audit (N4)"]
  T3 --> T4
  T4 --> T5["Tier 5<br/>Extensions X1–X15<br/>(if time)"]
  W["Writing track: runs alongside every tier"] -.-> T4
```

Tier 4 depends on Tier 2 and only *optionally* on Tier 3. If ANCHOR slips, external validation runs on the best baseline plus the conformal layer, and the project still meets the minimum bar.

| Tier | Goal | Effort (pd) | GPU-h | Success tier reached on exit |
|---|---|---|---|---|
| 0 | Prove infrastructure, data access and core code work | 8 | ≈ 2 | — |
| 1 | Clean cohort; baselines B0–B3; evaluation harness | 14 | 0 | — |
| 2 | First certified rule-out results; B4; segmentation-shift study | 10 | 10–20 | Minimum, internal only (external from Tier 4) |
| 3 | ANCHOR: tumour-bed prior, Siamese deep model, B5–B6, ablations | 18 | 40–80 | Good, if ANCHOR beats B2 |
| 4 | One-shot I-SPY 1 test, Mondrian guarantee, subgroup audit, decision curves | 8 | ≈ 5 | Minimum / Good completed |
| 5 | Extensions X1–X15 (if time) | as time allows | 20–60 | Excellent |
| — | Writing track (data card, CONSORT, figures, report, talk) | 10 | 0 | — |
| | **Total (excluding stretch)** | **≈ 68 pd** | **≈ 60–110** | |

Capacity check: 2 people × 8 weeks ≈ 80 pd at full time. Plan on roughly 60–70 effective pd alongside other courses, so the core tiers fit and Tier 5 is genuinely optional.

**Rough calendar share, for orientation only:**

| Tier | Share of the 8 weeks |
|---|---|
| T0 | ~1 week |
| T1 | ~1.5 weeks |
| T2 | ~1 week |
| T3 | ~2.5 weeks |
| T4 | ~1 week |
| Buffer + writing | ~1 week |

---

## Tier 0: Foundations and pre-flight checks

**Goal.** Nothing in the later tiers should fail for infrastructure, access, data-format or leakage reasons.
**Entry.** Proposal accepted.

| ID | Work package | Owner | pd | Runbook ref |
|---|---|---|---|---|
| T0.1 | Ada audit: GPU type and memory, storage quota, internet on login/compute nodes, walltime, environment build | E+R | 1.5 | A1–A5 |
| T0.2 | Course and partner logistics: mid-term date, report format, tell MNJ the project is selected, ask about the broken DOI | R | 0.5 | A6 |
| T0.3 | Inventory + 20-patient pilot download (T0 + T3 VOLSER series); extrapolate time and size | E | 1 | B1–B2 |
| T0.4 | Clinical labels (I-SPY 2 sheet), MAMA-MIA Synapse access, ID linkage, ACRIN-6698 overlap | R | 1.5 | B3, B4, B6 |
| T0.5 | Integrity: dcm2niix, SEG decoding, FTV cross-check, uni/bi-lateral handling, visual QC on 20 patients | E | 1.5 | C1–C3, C6 |
| T0.6 | Smoke tests: nnU-Net on 10 volumes, registration on 5 pairs, 3D ResNet memory test | E | 1 | D1–D3 |
| T0.7 | Smoke tests: conformal-threshold simulation, bootstrap / DeLong / Clopper–Pearson utilities, prediction-file format | R | 1 | D4–D6 |
| T0.8 | Repo skeleton, config system, run logging | R | 0.5 | §3 |

**Deliverables.**

- Ada facts sheet
- Pilot data on disk
- Decoded masks with a documented segment meaning
- Smoke-test log
- Repo with passing unit tests for `conformal/` and `eval/`

**Exit gate (go / no-go).** All of these must hold:

- A1–A5 pass
- Pilot download works and the full T0 + T3 size is known (expected ≈ 200 GB)
- Labels parse, with pCR available for ≥ 900 patients
- MAMA-MIA IDs link for ≥ 95% of patients
- D4 simulation gives mean FNR ≤ α

**Fallbacks.**

- No GPU yet: run Tiers 1–2 on CPU first; they need almost no GPU.
- Storage too small: download T3 first, convert, delete the DICOM, then T0.
- MAMA-MIA linkage fails: use the UCSF T0 analysis masks as the bed prior.

**What we can claim if we stop here.** Nothing scientific. This tier is pure de-risking, which is why it is kept short.

---

## Tier 1: Data pipeline and classical baselines

**Goal.** A frozen, documented cohort and the four classical baselines with confidence intervals.
**Entry.** Tier 0 gate passed.

| ID | Work package | Owner | pd | Compute |
|---|---|---|---|---|
| T1.1 | Full download of I-SPY 2 + ACRIN-6698 T0 + T3 derived series; NIfTI conversion; cached crops | E | 2 | CPU, ≈ 200 GB disk |
| T1.2 | Cohort flow (CONSORT): with T0 → with T3 → with pCR → with mask; data card with label definitions | E+R | 1 | — |
| T1.3 | Freeze `splits/ispy2_split_v1.csv`: 60/20/20, stratified by subtype × pCR; lock I-SPY 1 labels | R | 0.5 | — |
| T1.4 | Volumetric features: FTV, longest diameter, sphericity, BPE at T0 and T3, plus Δ | E | 2 | CPU |
| T1.5 | **B0** clinical-only and **B1** FTV threshold / logistic; reproduce published I-SPY 2 FTV AUC (≈ 0.76) | R | 1.5 | CPU |
| T1.6 | **B2** multi-feature logistic (published I-SPY 2 model, ≈ 0.81) | R | 1.5 | CPU |
| T1.7 | Radiomics features (PyRadiomics on PE-early and SER inside the UCSF volume of interest; T0 / T3 / Δ) | E | 2 | CPU, hours |
| T1.8 | **B3** radiomics models (LASSO logistic, gradient boosting; feature selection inside folds) | R | 1.5 | CPU |
| T1.9 | Evaluation harness: AUROC/AUPRC with bootstrap CIs, DeLong, calibration (Brier, slope, reliability plot), decision curves; one report per model | R | 2 | CPU |

**Deliverables.**

- Cohort table and CONSORT diagram
- Data card
- Frozen split file
- `preds/B0..B3.csv`
- Baseline report with CIs

**Exit gate.**

- B1 within about ±0.05 of the published I-SPY 2 FTV AUC. If not, find out why before going on: label definition, timepoint or FTV computation.
- B2 runs end to end.
- The harness produces the full metric table for any prediction file.

**Fallbacks.**

- B1 far from the published value: check C2 (FTV decoding) and C5 (pCR definition). Use the spreadsheet FTV if our computed FTV disagrees.
- Radiomics too slow: first-order + GLCM only.

**What we can claim if we stop here.** A clean, reproducible re-analysis of MRI response baselines on public I-SPY 2 data.

---

## Tier 2: Certified rule-out (N1) + segmentation shift (N3)

**Goal.** The headline contribution working on baselines, plus the evidence that motivates ANCHOR.
**Entry.** Tier 1 gate passed. Calibration-split scores exist for B0–B3.

| ID | Work package | Owner | pd | Compute |
|---|---|---|---|---|
| T2.1 | Probability calibration (temperature / isotonic) on the calibration split | R | 1 | CPU |
| T2.2 | Conformal risk control: plain + Mondrian (per subtype); yield vs α curves at α = 5%, 10%; high-probability version (NP umbrella / Clopper–Pearson) | R | 2 | CPU |
| T2.3 | Variance analysis: 100 re-splits of the pooled calibration + test sets; spread of yield and observed FNR | R | 1 | CPU |
| T2.4 | Segmentation-shift study: MAMA-MIA nnU-Net on all four I-SPY 2 visits; detection rate, false-positive volume and volume error by visit × response × subtype; out-of-fold models for T0 | E | 3 | GPU 10–20 h |
| T2.5 | **B4** (original pitch): nnU-Net mask on T3 → volume / SER / diameter + clinical → gradient boosting | E masks, R model | 1.5 | CPU |
| T2.6 | Mid-project write-up: baselines + certified yield + shift-study figures (doubles as the mid-term review) | E+R | 1.5 | — |

**Deliverables.**

- Certified-yield table for B0–B4 at α = 5% / 10% on the internal test split
- Yield-vs-α curves
- Segmentation-shift table + overlay figure
- Mid-term slides

**Exit gate.** **This is the minimum-pass bar.**

- Certified FNR ≤ 10% holds on the I-SPY 2 test split.
- At least one baseline has non-zero yield.
- The shift-study table is complete.

**Fallbacks.**

- Yield is zero at α = 5%: report α = 10% as primary (already the plan) and show the curve.
- nnU-Net inference is slow: restrict the shift study to T0 + T3 and a 200-patient subset.

**What we can claim if we stop here.**

- On public data, an MRI-based triage rule clears X% of patients at a certified ≤ 10% miss rate.
- Pre-treatment segmenters fail on post-treatment scans in measurable ways.

This is already a novel, defensible result.

---

## Tier 3: ANCHOR model (N2)

**Goal.** Test whether looking at the tumour bed, and comparing T0 with T3, raises the certified yield beyond B2.
**Entry.** Tier 2 gate passed. GPU access confirmed.

| ID | Work package | Owner | pd | Compute |
|---|---|---|---|---|
| T3.1 | T0→T3 registration: tumour-preserving method (Han et al. code), fallback ANTsPy rigid→affine→SyN; warp the expert T0 mask, dilate 5 mm, intersect with the T3 volume of interest; QC on 20 cases + registration success rate | E | 3 | CPU 40–100 h (parallel) or GPU < 2 h |
| T3.2 | Tumour-bed features: residual enhancing volume, fraction of baseline FTV, SER histogram (washout / plateau / persistent), bed radiomics | E | 2 | CPU |
| T3.3 | **B5** deep T3-only 3D ResNet-18 (MedicalNet init), 96³ tumour-centred crops | E | 2 | GPU ≈ 10–15 h |
| T3.4 | **B6** frozen foundation encoder (MST or Pillar-0) on T0 + T3 crops + linear probe | E | 1.5 | GPU ≈ 3–5 h |
| T3.5 | Siamese T0/T3 model with the bed-prior channel; 5 folds; 5-seed ensemble for the final model (disagreement drives *defer*) | E | 4 | GPU ≈ 25–50 h |
| T3.6 | Late fusion (B2 + bed features + deep score + subtype) → calibration → conformal layer | R | 2 | CPU |
| T3.7 | Ablations: no bed prior, no Δ, no subtype, deep-only vs tabular-only, Youden vs conformal, registration variants, expert vs nnU-Net T0 masks | E+R | 2.5 | GPU ≈ 5–10 h |
| T3.8 | **Freeze the model.** Tag the commit; no changes after this point | R | 0.5 | — |

**Deliverables.**

- `preds/B5, B6, ANCHOR.csv`
- Ablation table
- Tumour-bed overlay figures
- Frozen model tag

**Exit gate.** Model frozen, and ablations reported whatever the outcome.

- **Good** if ANCHOR's certified yield beats B2 at α = 10% in triple-negative and HER2+ disease (bootstrap CI of the difference excludes zero).
- If it does not, that is a reportable negative result, consistent with the LIMA trial.

**Fallbacks / cut order if time runs short.**

1. Drop the learned-registration ablation.
2. Drop B6.
3. Cut the Siamese ensemble from 5 seeds to 3.
4. Drop B5.

Keep T3.1, T3.2 and T3.6: tumour-bed features alone are enough to test H2.

**What we can claim if we stop here.** Whether tumour-bed-aware longitudinal modelling improves certified rule-out over volume + subtype, internally.

---

## Tier 4: External validation and audit (N4)

**Goal.** Show whether the result and the guarantee survive a cohort change.
**Entry.** Tier 2 gate passed. Model frozen: ANCHOR if Tier 3 finished, otherwise the best baseline.

| ID | Work package | Owner | pd | Compute |
|---|---|---|---|---|
| T4.1 | I-SPY 1 preprocessing with the frozen pipeline; recompute PE/SER from raw phases; order visits by date; same features | E | 3 | CPU, ≈ 80 GB |
| T4.2 | One-shot I-SPY 1 evaluation: AUROC, certified yield, observed FNR with Clopper–Pearson CI; plain vs Mondrian | R | 1.5 | CPU / GPU ≈ 2 h |
| T4.3 | Subgroup audit: yield and FNR by subtype, age band, site; forest plot | R | 1 | CPU |
| T4.4 | Decision-curve analysis at threshold probabilities of residual disease of 2–10% | R | 0.5 | CPU |
| T4.5 | Failure-case gallery: missed residual disease, with overlays and Grad-CAM / SHAP | E | 1.5 | GPU ≈ 1 h |
| T4.6 | Optional: Breast-MRI-NACT-Pilot as a second external test | E | 0.5 | CPU |

**Deliverables.**

- External-validation table
- Subgroup forest plot
- Decision curves
- Failure gallery

**Exit gate.** All final numbers are computed. The minimum / good criteria in the proposal can be checked.

**Fallbacks.**

- I-SPY 1 format problems: report on the subset that processes cleanly, with the exclusion count.
- The guarantee fails under shift: report it as a finding, then show weighted conformal or recalibration on 20% of I-SPY 1, clearly labelled.

**What we can claim if we stop here.** The full proposal. This is the normal end state.

---

## Tier 5: Extensions (do if time; pick by value per effort)

**Entry.** Tier 4 exit, or any time a GPU/CPU slot is idle and the core tiers are not blocked.
Each item is independent. Items in group A make the core claims stronger; B adds new evidence; C is presentation and impact.

**Data logistics, measured 12 Oct.**
- The laptop gets < 0.7 MB/s from IDC and has 15 GB free, so bulk DICOM always downloads on Ada (4–7 MB/s per stream).
- The laptop is used only for Hugging Face / Zenodo model weights, which then go to Ada with `ssh ada 'cat > file' < file`.
- Extra Ada download streams (CPU-only jobs) and IDC's GCS mirror are tried first to speed up X1–X3.

### A. Strengthen the core claims

| ID | Extension | Why it makes the project stronger | Data / compute | pd |
|---|---|---|---|---|
| X1 | **4-timepoint segmentation shift (N3+)**: nnU-Net at T1 and T2 as well (I-SPY 2 + ACRIN-6698) | Shows *how* the segmenter degrades during treatment, not only at the end; a stronger N3 figure | +~200 GB download (Ada, batched); ~10 GPU-h | 3 |
| X2 | **B6 foundation-encoder baseline** (Pillar-0 or MST/DINOv2) | Answers "would a foundation model have solved it?", which reviewers ask | Weights via laptop HF/Zenodo → Ada; ~5 GPU-h | 2 |
| X3 | **Tumour-preserving registration** (Han et al. 2026 code) vs ANTs SyNRA | Tests whether better registration improves the bed prior (N2); closes a known weak spot (median 53% of residual FTV inside the bed) | CPU / GPU, existing data | 2 |
| X4 | **Bed-margin and registration-quality sensitivity**: margin 0 / 5 / 10 mm; results stratified by `reg_qc_voi_dice` | Shows the N2 effect is not a tuning artefact | Existing features | 1 |
| X5 | **Guarantee robustness**: weighted (covariate-shift) conformal, and FNR by scanner vendor / field strength / site | The guarantee is the headline; shows where it holds and where it breaks | Existing preds | 1.5 |
| X6 | **Second external test: Breast-MRI-NACT-Pilot** (64 patients, 19.8 GB) | Two external cohorts instead of one | Ada download; frozen pipeline | 2 |

### B. New evidence

| ID | Extension | Value | Data / compute | pd |
|---|---|---|---|---|
| X7 | **Early-decision variant**: ANCHOR on T0 + T2 (mid-treatment), the same rule-out framing | Could identify likely responders before the last cycle; directly comparable to the trajectory papers | Needs T2 download (shared with X1) | 3 |
| X8 | **DWI / ADC add-on** on the ACRIN-6698 subset (266 cohort patients with DWI) | ADC adds signal in triple-negative disease (Li 2019); tests multiparametric rule-out | DWI series download (~0.8 TB total; fetch T3 only) | 3 |
| X9 | **Kinetic habitat maps** (washout / plateau / persistent clusters in the bed, T0 → T3) | Interpretable imaging biomarker; cheap from existing crops | Existing crops | 2 |
| X10 | **Self-supervised pretraining** of the 3D encoder on unlabeled crops (all visits) | May lift the deep model above the tabular model | ~20 GPU-h | 3 |

### C. Presentation and impact

| ID | Extension | Value | pd |
|---|---|---|---|
| X11 | **Demo app**: upload T0/T3 NIfTI → bed overlay + three-way decision (Gradio) | Strong for the talk and for the clinical partner | 2 |
| X12 | **Clinical-impact table**: per 100 patients, surgeries avoidable vs residual cancers missed, by subtype and α | Translates the result into the surgeon's decision | 0.5 |
| X13 | **Voxel attribution / counterfactual overlays** on T3 | Explainability figure for the report | 2 |
| X14 | **MNJ cohort run** (optional bonus; not expected, nothing depends on it) | Indian validation, if data ever arrives | 3–5 |
| X15 | **Workshop paper draft** (MICCAI / ISBI breast or uncertainty workshop) | External recognition | 4 |

**Suggested order if time appears:** X4 → X12 → X5 → X2 → X3 → X1 → X6 → X11 → X7 → X9 → X8 → X10 → X13 → X15. (X14 only if MNJ data unexpectedly arrives.)

The cheapest items (X4, X12, X5) reuse existing outputs and take about 1 day together. X1/X7/X8 share one extra download pass, so do them together if at all.

---

## Writing track (runs alongside, about 10 pd)

| When (tier) | Output |
|---|---|
| T0–T1 | Data card, CONSORT diagram, methods draft (data + baselines) |
| T2 | Mid-term slides; results section 1 (baselines, certified yield, shift study) |
| T3 | Methods for ANCHOR; ablation table |
| T4 | Results section 2 (external, subgroups); discussion including "the bar we do not yet clear" |
| End | Final report (8–10 pages, CLAIM / TRIPOD+AI checklist), 15-minute talk, code release |

---

## Critical path and key dependencies

```text
T0 data access (B2-B4) -> T1 cohort + split freeze -> T2 conformal on baselines -> T4 external test
                                                   \-> T3 registration -> bed features -> fusion -/
```

- **Longest pole:** the full download (T1.1) and registration (T3.1). Start the download the moment the T0 gate passes. Run registration as a background CPU array job while the baselines are built.
- **Hard rule:** I-SPY 1 labels are opened once, in T4.2.
- **Hard rule:** the split file is frozen in T1.3 before any model trains.

## Risk register by tier

| Tier | Main risk | Early signal | Response |
|---|---|---|---|
| 0 | Ada storage, internet or GPU limits | A1–A4 fail | Download elsewhere and rsync; CPU-first ordering |
| 1 | B1 does not reproduce the literature | AUC off by > 0.05 | Audit FTV decoding and pCR definition before continuing |
| 2 | Zero yield at α = 5% | Yield curve flat near 0 | α = 10% primary; report the curve |
| 3 | ANCHOR does not beat B2 | Fold-level AUROC ≈ B2 | Negative result is reportable; the contribution is N1 |
| 3 | Registration fails on many cases | QC overlap < 0.85 in > 20% | Affine-only; UCSF T3 volume of interest as the bed |
| 4 | Guarantee breaks on I-SPY 1 | Observed FNR > α | Report as a finding; weighted conformal / recalibration |
| 4 | I-SPY 1 preprocessing differs | PE/SER mismatch | Recompute from raw phases with I-SPY 2 code |

## Definition of done

- [ ] All tiers 0–4 exit gates passed (or a documented fallback taken)
- [ ] Every number in the report traces to a `preds/*.csv` file and a tagged commit
- [ ] Code, split file and configs released; one command reproduces Tier 1–2 tables
- [ ] Report states plainly: certified exclusion on retrospective trial data is not evidence that surgery can be skipped
