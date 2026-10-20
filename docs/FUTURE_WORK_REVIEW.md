# What else would add value: review and deep analysis (14 Oct 2026; review updated 19 Oct)

Written after Tiers 0–4 were completed and committed (tags / commits in [STATUS.md](STATUS.md)). Inputs:
- our own results;
- a literature scan: [reports/lit_scan_2026-10-14.md](../reports/lit_scan_2026-10-14.md);
- Rohan's ideas: [reports/future_work_user_ideas.md](../reports/future_work_user_ideas.md);
- data / compute checks done today.

## 0. Review after rounds 1–4 (19 Oct 2026, Ekansh)

Everything in §3 below has been run except D2 (multi-task Siamese), D4 (kinetic habitats), G1–G4 (release / papers) and the optional MNJ cohort. Results are in [STATUS.md](STATUS.md) (grouped table) and `reports/*_summary.md` (28 summaries).

### 0.1 Where the project stands
- **The main claim holds.** A certified rule-out (CRC, α = 10%) kept its miss rate on I-SPY 2 test, I-SPY 1 and NACT-Pilot, and on average over 200 re-splits.
- **Strong supporting findings:**
  - segmenters fail after chemotherapy (B3);
  - parity with the radiologist, plus the "both agree" rule (R1);
  - the staged 12-week rule worked on 3 cohorts (B4, v2, G7);
  - a deployment toolkit (A1, S2, C1, A8);
  - robustness to acquisition shifts and to an abbreviated protocol (X8, P4).
- **Honest limits:**
  - NPV is about 0.7;
  - protection is uneven by subtype and vendor;
  - image models add AUROC, not yield (B5, X6, A2);
  - single-split yield comparisons are unreliable (E9);
  - both external cohorts come from the UCSF / I-SPY network.

### 0.2 Threats to validity a reader will raise (and our answer)
| Question | Status |
|---|---|
| "Is the guarantee real or one lucky split?" | Answered: 3 cohorts + 200 re-splits (E9) |
| "Did you overfit to I-SPY 1?" | **Partly open.** I-SPY 1 labels have been used in about 10 analyses since the Tier 4 unlock (R1, S2, P4, X6, F1, A1, A3, A6, C1, C3b, …). Only the Tier 4 one-shot and NACT-Pilot (E2, G7) are clean external tests. The report must label every other I-SPY 1 number as descriptive |
| "Does it need an expert?" | **Open.** The tumour bed uses the expert T0 mask (MAMA-MIA). The nnU-Net T0 mask works before treatment (Dice 0.64), but ANCHOR with an automatic T0 mask was never tested (listed as "not run" at the Tier 3 freeze) |
| "Does it work with modern therapy?" | **Open.** I-SPY 2 has 13 treatment arms (immunotherapy 64 patients, HER2-targeted about 257, PARP + platinum 62); never audited. Immunotherapy is now standard for TN (KEYNOTE-522) |
| "Is it fair across patients?" | **Partly open.** Audited by subtype, vendor and site; never by race (97 Black, 57 Asian patients in I-SPY 2), age or menopausal status, which the TRIPOD+AI fairness item asks for |
| "Can't you just retrain the segmenter on post-treatment scans?" | **Open.** B3 shows a pre-treatment segmenter fails; whether a segmenter trained on T3 FTV masks recovers is untested |
| "Is the staged rule robust?" | Single splits only (B4 cal halves, v2 test, G7). E9 showed single splits mislead |
| "Can someone reproduce your numbers?" | Scripts exist per experiment, but there is no one-command rebuild and no audit that every number in the summaries matches its script |

### 0.3 Round 5 menu (ranked by value)

**Progress (19 Oct, 15:00):**
- Done: report v1 (+ figures: evidence summary, pipeline, demo; related work; verified references), H2 / H3, H6 (negative), H7, H8 (women ≥ 60), numbers audit (H5, slim version), X5b (occlusion vs Grad-CAM).
- Done: H1 (fully automatic pipeline acceptable, [h1_summary](../reports/h1_summary.md)), H4 (post-treatment segmenter does not fix the shift, [h4_summary](../reports/h4_summary.md)), demo occlusion maps. Round 5 complete.

| # | Item | Why it adds value | Data / compute | Effort |
|---|---|---|---|---|
| 1 | **Report draft v1** (all sections, figures, TRIPOD+AI / CLAIM) | The graded deliverable; the work exists, the story is clear; writing it now exposes gaps while there is time | none | 4–6 days |
| 2 | **H1: automation audit.** ANCHOR with the nnU-Net T0 mask instead of the expert mask (pre-registered) | Answers "does it need an expert?"; a fully automatic pipeline is what a hospital like MNJ could run | Re-run the frozen pipeline with an nnU-Net bed (Ada, about 20 h on 4 shards); re-score tabular + frozen CNN; cal / I-SPY 1 / NACT | 2 days + compute |
| 3 | **H2: treatment-arm and demographic audit** (pre-registered) | Does the guarantee hold for immunotherapy, HER2-targeted, PARP / platinum arms, Black and Asian patients, age < 40, premenopausal? Uses the A3 re-split method (pooled realised FNR per group) + leave-one-treatment-class-out (E3 style) | I-SPY 2 clinical table (already local); CPU | 1 day |
| 4 | **H3: staged-rule robustness over 200 re-splits** (pre-registered) | Turns one of our most novel results (certify at 12 weeks) from single-split evidence into robust evidence (E9 method) | CPU | 0.5 day |
| 5 | **H4: post-treatment segmenter** | Train nnU-Net (2D / 3d_lowres, 1 fold) on I-SPY 2 train T3 FTV masks: does the false-tumour rate in pCR fall, and does its volume beat the tumour bed for the rule-out? Settles the obvious objection to B3 | Ada GPU 1–2 days | 2 days |
| 6 | **H5: reproducibility + numbers audit** | `scripts/reproduce_all.sh` regenerates every CPU table from `preds/`; a checker compares headline numbers in `reports/*_summary.md` with regenerated outputs; unit tests for the CRC / weighted / mix code | CPU | 1–2 days |
| 7 | **H6: prognostic value of the ANCHOR score** | I-SPY 1 RFS (63 events): does the score stratify recurrence beyond pCR / RCB (Cox)? Adds a prognostic angle; descriptive because I-SPY 1 has been seen | CPU | 0.5 day |
| 8 | **H7: prospective validation protocol for MNJ** (document) | Sample size (≈ 185 residual cases for an upper bound of 0.15; 62 for 0.20), A1 recertification with about 30 local cases + monitor, S2 weights for an Indian subtype mix, P4 abbreviated protocol: a concrete next step for the clinical partner | none | 0.5 day |

**Considered and not recommended:**
- **More CNN architectures, foundation encoders, D2, D4, self-supervised pretraining.** B5, X6 and A2 show image models add AUROC but not certified yield, so another variant is unlikely to change the conclusion.
- **More looks at the I-SPY 2 test split.**
- **QIN-Breast** (E1, unusable).
- **Breast-only vs nodal decomposition.** Only 2 of 56 NACT residual cases are nodal-only, and I-SPY 1 / 2 do not record it separately.
- **Field-strength audit.** It needs DICOM headers that are not in the IDC index; the vendor audit (C3) covers most of it.

**Suggested order:**
1. H3 and H2 (CPU, a day, pre-register first).
2. Start H1 on Ada in parallel (the longest compute).
3. Then H4.
4. The report draft runs alongside from now.
5. H5 before the report is final.
6. H6 and H7 when convenient.

---

> **Status history (16–18 Oct).** The menu below (§1–§6, written 14 Oct) was approved in full and run in four rounds: round 1 (A1–A6, C1, C3, C5, E2), the four-visit study (B1–B5, v2), round 2 (E3, C3b, C6, D3, C7, A7, A8), round 3 (R1, S2, F1, P4, X5, X6, G7, X8) and round 4 (E9, N10). MNJ data is not expected; no analysis depends on it.

Originally written as a menu for review (nothing had been started).

**Ground rule.** Nothing below predicts pCR from the pre-treatment scan alone. That is the other team's topic. Everything uses during-treatment or after-treatment imaging, the decision layer, or the tumour's trajectory.

---

## 1. What our results actually tell us (the diagnosis)

| Finding | Evidence | What it implies for further work |
|---|---|---|
| **The certified rule-out works and transfers** | I-SPY 2 test FNR 0.052. I-SPY 1 FNR **0.098 (0.043–0.183)** at α = 10%, 60% of pCR cleared, AUROC 0.847 | The core claim stands. Build on the *decision layer*, not on squeezing AUROC |
| **The guarantee is marginal, not per subgroup** | Forest plot. FNR ≈ 0 in HR+/HER2− (but 0–17% of pCR cleared). FNR 0.14–0.50 in TN and HR−/HER2+ | Subgroup-conditional guarantees are the obvious statistical next step. Errors concentrate where pCR is common |
| **FNR ≠ the risk of the cleared patient** | NPV 0.69 (I-SPY 1), 0.76 (I-SPY 2 test). Decision curves: no model beats operate-on-all at 2–10% risk thresholds | A guarantee on the **false-omission rate** (1 − NPV) is what a surgeon actually needs; it is a different statistical target. The honest framing today is triage to biopsy |
| **Some features break the guarantee under shift** | BPE-using models: FNR 0.22–0.23 on I-SPY 1. The pre-specified transportable variant held | A *pre-deployment feature-transportability check* is a real, testable contribution |
| **Per-subtype (Mondrian) calibration made things worse** | I-SPY 1 FNR 0.195 vs 0.098 plain; HER2+ cal strata have only 15 / 27 residual cases | Conditional guarantees need **more calibration data per group**, which links to local recertification |
| **The deep branch adds AUROC, not yield** | Fused cal AUROC 0.786 vs 0.774 tabular; % of pCR cleared 33% vs 34%. Deep-only models clear 8–20% | The deep models separate the middle of the score range, not the low-risk tail. Training for the decision (§3 A2) targets exactly this |
| **Failures are mostly "imaging-invisible" residue** | 14 cleared residual cases. 12 / 14 TN or HER2+. 6 / 14 had no enhancing tissue at T3 | DCE at T3 alone cannot see these. The levers are mid-treatment trajectory (§3 B), DWI (D3), breast-only vs nodal labels (C5) |
| **Some failures are registration failures** | 3 / 14 had warped-VOI Dice ≈ 0, so the bed was misplaced | A registration-QC deferral rule and a better registration (C1) are cheap, direct fixes |
| **External evidence is narrow** | One external cohort, same trial network, older era | QIN-Breast (independent site and vendor), NACT-Pilot, and ideally MNJ (§3 E) |

---

## 2. How ideas are scored

**Value** has three parts:
- *novelty*: no published equivalent found in the scan;
- *clinical relevance*: changes a decision a treating hospital could make;
- *how much it strengthens the paper*: fixes a weakness listed in §1.

**Feasibility** has three parts:
- data exists publicly;
- compute fits Ada (4 GPUs, 40 CPUs, 4-day jobs);
- risk of a null result. A null result is still reportable if pre-registered.

Each idea gives effort in **person-days (pd)** and compute.

---

## 3. Candidate work packages

### A. Method contributions on the decision layer (highest value; mostly CPU)

**A1. Local recertification under shift: "how many labelled local patients does a new hospital need?"** *(Rohan's top idea)*

- **Why it matters**
    - The miss-rate guarantee is computed only among residual-disease patients, so it is unaffected by a change in pCR prevalence. It is *not* protected against a scanner / site / protocol shift.
    - We showed both sides of this: the transportable model held on I-SPY 1, the BPE models broke.
    - A hospital adopting the model needs to know how many of its own labelled patients are enough to re-certify the threshold.
    - The scan found no paper answering this for any imaging rule-out.
- **Design**
    - Treat I-SPY 1 (n = 112) as the "new hospital".
    - For m = 10, 20, 30, 50, 75 labelled local patients, use 1,000 random draws, and evaluate on the remaining patients.
    - Strategies to compare:
        1. I-SPY 2 threshold as is (no local data);
        2. local-only CRC;
        3. pooled I-SPY 2 + local CRC;
        4. **weighted CRC**: density ratio from a domain classifier on *unlabelled* local features (Tibshirani 2019 style), plus the m labelled cases;
        5. Mondrian with pooled fallback;
        6. high-probability (Neyman–Pearson / Clopper–Pearson) local threshold.
    - Outputs:
        - P(realised FNR > α) vs m;
        - % of pCR cleared vs m;
        - "minimum m to restore the guarantee with 90% probability".
    - Theory: CRC needs n₁ ≥ 1/α − 1 residual cases for a non-trivial threshold (≥ 9 at α = 10%, ≈ 13 patients at 73% prevalence). The high-probability version needs ≈ 59 at α = δ = 5%.
    - Also run it on the *broken* models (B2, ANCHOR-tab with BPE), to show recertification **repairs** a model whose guarantee failed.
- **Sequential monitoring extension**
    - Deploy with the I-SPY 2 threshold, then watch incoming labelled cases with an anytime-valid test (e-process / SPRT on the FNR).
    - Question: how many cases until a broken guarantee is detected?
    - This turns into a post-deployment monitoring recipe.
- **Caveat**
    - I-SPY 1 labels are already unlocked, so this is a *transfer analysis*, not a fresh external test.
    - Pre-register it anyway, and repeat on QIN-Breast / NACT-Pilot (E1 / E2) as unseen targets.
- **Effort / compute:** 5–7 pd, CPU only.
- **Paper-level contribution:** yes; this is the core of a methods paper.

**A2. Train for the decision, not for AUC** *(Rohan)*

- **Why:** our deep models have decent AUROC but clear few patients at a certified FNR. The objective (BCE) ignores the low-risk tail where the decision happens.
- **Methods**
    1. Partial-AUC optimisation in the high-sensitivity region (TPR ≥ 0.9; LibAUC-style surrogate). Cheap and well understood.
    2. **Conformal training** (Stutz et al., ICLR 2022 style): differentiable soft-quantile threshold on the residual-disease scores inside each mini-batch. The loss is the soft yield on pCR patients plus a penalty on soft FNR above α.
    3. The same objective for the tabular / stacker layer (small, fast to iterate).
- **Compare** against post-hoc thresholding of the BCE models: yield at the certified FNR, with the same seeds and folds.
- **Effort / compute:** 6–10 pd. GPU about 40–80 h (re-train the Siamese ensemble plus 2 variants).
- **Risk:** medium. Mini-batch quantile estimates are noisy with about 30 % pCR, so balanced or large-batch sampling is needed.

**A3. Guarantees that hold per subgroup**

- **Why:** the forest plot shows FNR concentrated in TN and HER2+. Plain CRC averages over groups, and Mondrian with small strata failed.
- **Methods**
    - Conditional conformal over overlapping groups (Gibbs–Cherian–Candès 2023): subtype × registration-QC × scanner vendor.
    - Hierarchical / shrinkage thresholds, with partial pooling across subtypes.
- **Report** per-group realised FNR with Clopper–Pearson intervals on I-SPY 2 (re-splits) and I-SPY 1.
- **Effort / compute:** 4–6 pd, CPU.

**A4. Certify what the surgeon needs: false-omission rate (1 − NPV) instead of FNR**

- **Why**
    - FNR ≤ 10% still left about 30% of cleared patients with residual disease (NPV 0.69).
    - A patient asks "if I am cleared, what is my chance of residual cancer?". That is the false-omission rate, and it depends on prevalence.
- **Method**
    - Conformal selection (Jin & Candès 2023; FDR control with conformal p-values): select patients as "no residual disease" while controlling the expected false-omission rate ≤ q.
    - Report the yield at q = 5–15%.
    - Show honestly how it collapses for the low-pCR subtypes.
- **Value:** directly answers the decision-curve finding. It is also the right metric for the MRI + biopsy pathway (A5).
- **Effort / compute:** 3–4 pd, CPU.

**A5. MRI-AI + biopsy pathway simulation**

- Use published biopsy sensitivities (NRG-BR005 about 50%; MICRA FNR 37%; intelligent VAB FNR 0–5%) as plug-in parameters.
- Simulate the pathway: ANCHOR clears → targeted biopsy → omission only if both are negative.
- Report pathway FNR, number of biopsies, and surgeries avoided per 100 patients, by subtype.
- Compare with the OPTIMIST imaging rule (size ≤ 1 cm and SER ≤ 1.6), recomputed from our maps.
- **Effort / compute:** 3–4 pd, CPU. This is the "impact per 100 patients" table (X12) done properly.

**A6. Feature-transportability check before deployment**

- **Why:** BPE broke the guarantee, and we only caught it because we reasoned about mask definitions in advance.
- **Method**
    - Per-feature two-sample tests and a domain-classifier shift score on *unlabelled* target data.
    - Flag features whose shift exceeds a threshold, then re-fit the model without them (as we did by hand for ANCHOR-tab-core).
    - Validate on I-SPY 1: does the automatic screen pick BPE / enhancement fraction and keep the guarantee?
- **Effort / compute:** 3 pd, CPU. Small but publishable alongside A1.

### B. The longitudinal study: T0 → T1 → T2 → T3 (Rohan's idea; uses the mid-treatment visits)

**Data check (done today)**
- **816 I-SPY 2 patients** have UCSF analysis masks at all four visits: T0, T1 (about 3 weeks), T2 (about 12 weeks), T3.
- 851 have T0 / T1 / T3; 827 have T0 / T2 / T3.
- Extra download: **≈ 341 GB** (VOLSER T1 + T2).
- Our pipeline already reads VOLSER, so the main work is new registration chains and features.
- Estimated pipeline time: **≈ 25–30 h** on 4 shards.
- **Storage:** about 8 GB more crops; home2 has 7.8 GB free. Options:
    - store 64³ crops;
    - move models to scratch;
    - ask Ada admins for a compute-visible share.

**B1. Tumour trajectory atlas and phenotypes**

- **Per visit:** FTV, longest diameter, components, sphericity, kinetics (PE, SER, washout fraction), BPE, bed-residual.
- **Trajectory models**
    - Mixed-effects growth curves (log FTV vs time) per subtype.
    - Latent-class trajectory clustering into phenotypes: early complete responder / late responder / stable / fragmenting / rebound.
- **Questions:** which trajectories end in pCR? Where does ANCHOR fail? Do the 14 failure cases share a trajectory?
- **Prior work:** Onishi 2023 (n = 432) used ΔFTV1 / ΔFTV2 only (AUC 0.85 with high-quality masks). No four-visit trajectory modelling or phenotyping inside a decision rule was found.
- **Effort / compute:** 6–8 pd after the pipeline run. CPU for analysis.

**B2. How the tumour shrinks and moves: spatial change maps**

- **Chained registration** T0 → T1 → T2 → T3 (tumour-preserving where possible) vs direct T0 → T3. This also answers whether direct registration distorts the bed.
- **Shrinkage pattern, quantified automatically** (the literature is mostly qualitative and n < 60):
    - concentric vs fragmented: component count, convex-hull ratio, dispersion of residual enhancement around the original centroid;
    - "centripetal index": does the residual sit at the core or the rim of the original tumour?
- **Movement**
    - Centroid displacement between visits.
    - Dice of consecutive FTV masks after registration (how much of T_k's enhancement persists in T_{k+1}).
    - New enhancement outside the prior bed, a marker of multifocal residue.
- **Jacobian / parametric response maps** of PE and SER inside the bed (Jahani 2019 did this on I-SPY 1; none on I-SPY 2).
- **Questions**
    - Is fragmented shrinkage over-represented among the cleared-but-residual patients?
    - Does a "rim-residual" pattern predict non-pCR better than volume?
- **Effort / compute:** 8–12 pd. CPU registration about 30–60 CPU-h.
- **Output:** a natural MICCAI-workshop / imaging-journal paper, separate from the methods paper.

**B3. Segmentation-shift curve across visits**

- Run the MAMA-MIA nnU-Net at T1 and T2 as well (extension X1).
- Plot the false-tumour rate in pCR patients and the Dice vs UCSF FTV as a function of treatment exposure (T0 → T3), per subtype.
- Extends our finding (91% false "tumour" in pCR at T3) into a curve. No per-visit analysis on I-SPY 2 was found.
- **Effort / compute:** 3–4 pd. GPU about 10–15 h, inference only.

**B4. Staged decision: certify at T2, otherwise wait for T3**

- **Question:** can some patients be certified already at 12 weeks, with the overall FNR across both stopping points ≤ α?
- **Method:** Learn-then-Test over (λ_T2, λ_T3), or an α-split between stages.
- **Output:** a "when can we stop imaging" curve, i.e. the fraction of pCR patients certified at T2 vs T3.
- **Clinical hook:** I-SPY 2.2 already redirects therapy after each block. No finite-sample FNR guarantee for a multi-visit rule was found.
- **Effort / compute:** 5–7 pd (needs B1 features). CPU.

**B5. Trajectory-aware deep model** (only if B1 shows trajectory signal)

- A sequence model over the four registered bed crops (ConvGRU / temporal transformer, bed mask as a channel).
- Compare with Jing 2024's ConvLSTM (AUROC 0.833, T0–T2 + clinical) and with our fused model, at the certified operating point.
- **Effort / compute:** 8–10 pd. GPU about 80–150 h.
- **Risk:** LIMA-type null result. Do it only after A2, so the model is trained for the decision.

### C. Robustness and failure modes

- **C1. Registration**
    - Tumour-preserving registration (Han 2026, Radiology: AI; code public) vs ANTs SyN.
    - A **QC deferral rule**: send to "defer" if warped-VOI Dice < τ or bed overlap < τ. Would have caught 3 / 14 failures.
    - Effort: 4–6 pd. CPU / GPU.
- **C2. Bed margin sensitivity** (X4): 0 / 3 / 5 / 10 mm; results stratified by registration quality. Effort: 2 pd. CPU, but needs features recomputed from crops.
- **C3. Scanner / vendor / field-strength audit:** realised FNR per vendor (GE / Siemens / Philips) on I-SPY 2 re-splits and I-SPY 1. Effort: 2 pd.
- **C4. Phase-count robustness**
    - I-SPY 1 has 3–6 phases; I-SPY 2 has 6–8.
    - Recompute I-SPY 2 features from a subsampled 3-phase protocol, to measure how much of the shift is protocol.
    - Effort: 2–3 pd.
- **C5. What the label means**
    - I-SPY 1 has **RCB class and RFS** (checked today); I-SPY 2 public has pCR only.
    - Analyses:
        - RCB 0–I vs II–III as a second endpoint;
        - whether the cleared-but-residual patients are RCB-I (low burden, similar prognosis to pCR);
        - RFS of cleared vs not-cleared patients;
        - breast-only vs nodal residue, where derivable.
    - This turns "failures" into graded evidence. Effort: 3–4 pd. I-SPY 1 only.

### D. Better models (lower expected value: LIMA shows the ceiling, so do these only behind A2)

- **D1.** Pretrained initialisation (MedicalNet) and a frozen foundation encoder (Pillar-0 / MST) + linear probe (B6, planned). The scan suggests a low gain (Pillar-0 longitudinal AUROC 0.736). GPU about 20–40 h. 4–5 pd.
- **D2.** Multi-task Siamese: auxiliary losses for bed-residual FTV and SER, to force attention onto enhancement. 4–6 pd.
- **D3. DWI / ADC add-on** (ACRIN-6698 subset)
    - About 230–380 patients have ADC maps with **manual whole-tumour masks at every visit** (checked today).
    - ADC is strongest in triple-negative disease, exactly where our failures concentrate.
    - Plan: an ADC-in-bed change feature, then the gain in certified yield on that subset.
    - 5–7 pd; download about 30–60 GB.
- **D4.** Kinetic habitat maps (washout / plateau / persistent clusters) and their T0 → T3 evolution. 5–7 pd. Overlaps B2.

### E. Independent external validity

- **E1. QIN-Breast** (Vanderbilt, Philips 3T)
    - 68 patients, DCE + DWI + SEG, 2–6 MRI visits each (checked in IDC; 11 GB).
    - To check: which visit is pre-surgery, and whether pCR labels exist (TCIA clinical file).
    - A truly independent site and vendor. Small, so a stress test with wide CIs.
    - Doubles as the clean target for A1 and A6.
    - 4–6 pd (new loader).
- **E2. Breast-MRI-NACT-Pilot** (UCSF): 64 patients, the same series layout as I-SPY 1, so our loader should work nearly unchanged. Less independent (UCSF). 2–3 pd.
- **E3. MNJ cohort** *(optional bonus; data not expected, nothing depends on it)*
    - The most valuable possible test: an Indian population, different scanners, and the actual partner.
    - Needs ethics approval and de-identified DICOM plus pathology.
    - A1 (local recertification) is the exact method any new site (MNJ included, if data ever came) would use: their first 30–50 labelled cases re-certify the threshold.
    - Start the ethics conversation now; it is the long pole.
- **E4.** Data harmonisation for external sets: intensity / phase-timing normalisation, and documentation of FTV threshold differences (70 / 90 / 100%).

### F. Statistical rigour (what reviewers check) *(Rohan)*

- **Pre-register every new analysis** in `reports/` before running it, as we did for Tier 4. Keep the test-access log.
- **Note:** the I-SPY 2 test split has now been accessed 4 times (Tier 1 ×2, Tier 2, final), and I-SPY 1 once. New models should be compared on the *same frozen* splits, with any further test looks logged and justified. New clean evidence should come from E1–E3.
- **Seeds:** the deep models already have 5 seeds. Report the seed spread for every deep number, and add 3 split seeds for the CV.
- **Intervals:** CIs on every number (bootstrap for AUROC, Clopper–Pearson for FNR), and DeLong / paired bootstrap for model comparisons.
- **Calibration:** calibration plots and slope / intercept for the fused model on both cohorts.
- **Reporting checklists:** TRIPOD+AI and CLAIM checklists filled as we go.
- **Sample size:** a power statement for the subgroup FNRs (what CI width the data can support).

### G. Release and impact *(Rohan)*

- **G1. Public benchmark: "post-NAC tumour-bed rule-out"**
    - Frozen split, registered tumour-bed masks for I-SPY 2 T3 (and T1 / T2 after B), feature tables, evaluation and conformal scripts, and baseline predictions.
    - Check the TCIA data-use terms for redistributing derived masks: most I-SPY collections are CC BY 4.0 (to verify).
    - 4–6 pd.
- **G2. `anchor-crc` mini-library:** CRC, Mondrian, NP, conformal selection and recertification routines with tests. Doubles as the code release. 3 pd.
- **G3. Demo app:** upload T0 / T3 NIfTI → bed overlay, score, certified decision, defer flag (X11). 4–5 pd.
- **G4. Papers**
    1. Methods (A1 + A4 + A6, ANCHOR as the case study): "certified rule-out under shift and how to re-certify locally".
    2. Longitudinal imaging (B1 + B2 + B3): "how breast tumours shrink and move under NAC, and why post-treatment segmenters fail".
    - Workshop targets in the proposal: MICCAI / ISBI breast or UNSURE workshops.

---

## 4. Ranked shortlist (value × feasibility)

| Rank | Package | Why it ranks here | Effort | Compute | Uses T1 / T2 |
|---|---|---|---|---|---|
| 1 | **A1** local recertification (+ sequential monitoring) | Novel, practical, relevant to any adopting site, cheap | 5–7 pd | CPU | – |
| 2 | **B1 + B2** trajectory atlas and spatial change maps | Rohan's idea; large, unique data; clearly separate from pre-chemo work; standalone paper | 14–20 pd | 30 h pipeline + CPU | **Yes** |
| 3 | **A4** false-omission-rate guarantee | Fixes the biggest honest weakness (NPV 0.7) | 3–4 pd | CPU | – |
| 4 | **B4** staged T2 / T3 certification | First finite-sample multi-visit rule; strong clinical story | 5–7 pd | CPU | **Yes** |
| 5 | **A2** decision-focused training | Turns the safety layer into a method; targets the deep branch's weakness | 6–10 pd | 40–80 GPU-h | optional |
| 6 | **C1** registration + QC deferral | Cheap; fixes 3 / 14 failures | 4–6 pd | CPU / GPU | optional (chained) |
| 7 | **E1 + E2** QIN-Breast + NACT-Pilot | Clean, independent external evidence | 6–9 pd | small | – |
| 8 | **B3** segmentation-shift curve | Extends a finding that already looks new | 3–4 pd | 10–15 GPU-h | **Yes** |
| 9 | **A3 + C3** subgroup-conditional guarantees + vendor audit | Addresses the forest-plot heterogeneity | 6–8 pd | CPU | – |
| 10 | **A5 + C5** biopsy-pathway simulation; RCB / RFS endpoints | Clinical impact table; grades the failures | 6–8 pd | CPU | – |
| 11 | **D3** DWI / ADC in the bed | Targets the TN failure group | 5–7 pd | download 30–60 GB | **Yes** (ADC at T1–T3) |
| 12 | **A6** feature-transportability check | Small, publishable with A1 | 3 pd | CPU | – |
| 13 | **G1–G3** benchmark, library, demo | Citations, reproducibility, presentation | 11–14 pd | – | – |
| 14 | **B5, D1, D2, D4** further models | Expected gains small (LIMA); only after A2 | 20+ pd | 100+ GPU-h | partly |
| – | **E3** MNJ cohort | Optional bonus only: data not expected | external | – | – |

**Total for ranks 1–10:** about 70–90 pd. With two people and seven weeks this is ambitious but possible if A and B run in parallel: Rohan takes the statistical / decision layer (A), Ekansh the imaging / longitudinal side (B, C1).

---

## 5. Suggested order (if all approved)

1. **Week 1**
    - Start the B pipeline run (T1 / T2 download + features + chained registration; about 30 h unattended).
    - In parallel: A1 + A6 + A4 on CPU. Pre-register each first.
2. **Week 2**
    - B1 trajectories + B3 segmentation curve (once the pipeline lands).
    - C1 registration QC rule.
    - Write E1 / E2 loaders.
3. **Week 3**
    - B2 spatial maps.
    - B4 staged certification.
    - A2 decision-focused training (GPU, background).
4. **Week 4**
    - E1 / E2 external tests (pre-registered; the clean targets for A1 / A6).
    - A3 / C3 subgroup guarantees.
    - A5 / C5 pathway and RCB analyses.
5. **Weeks 5–7**
    - D3 if time.
    - G1–G3 release and demo.
    - Two paper drafts + final report + talk.

Each step ends with a commit, a gate note in `reports/`, and STATUS / CHECKLIST updates, as in Tiers 0–4.

## 6. Decisions needed from Rohan

1. Which ranked items to approve (all of 1–10?), and whether Ekansh owns B.
2. Storage for the T1 / T2 run: smaller crops, cleaning home2, or asking Ada admins.
3. ~~Whether to start the MNJ ethics / data conversation now (E3).~~ Resolved 16 Oct: MNJ data is not expected; nothing depends on it.
4. Whether QIN-Breast clinical labels are acceptable to download from TCIA (licence check), and the same for releasing derived masks (G1).
