# STATUS (last updated Thu 19 Nov 2026)

**Owner from 16 Oct: Ekansh** (Rohan did Tiers 0–4 on 12–14 Oct, see [HANDOFF_NOTES.md](history/HANDOFF_NOTES.md)); a teammate continues from GitHub from late October. The formal report is due **end of November 2026**. An MNJ point of contact was assigned on 26 Oct (see "MNJ" below); patient-level MNJ data is not expected within the course and nothing depends on it.

**Other docs:**
- [README.md](../README.md): overview, results, quick start. [REPRODUCE.md](../REPRODUCE.md): three-level reproduction guide (tested on a fresh clone 20 Oct).
- [reports/INDEX.md](../reports/INDEX.md): every experiment, by theme.
- [CHECKLIST.md](CHECKLIST.md), [FUTURE_WORK_REVIEW.md](FUTURE_WORK_REVIEW.md), [ADA_SETUP.md](ADA_SETUP.md) (cluster, storage, backups), [reports/DATA_CARD.md](../reports/DATA_CARD.md), [reports/reporting_checklists.md](../reports/reporting_checklists.md).
- Proposal PDF in `docs/`.

## ▶ Resume here (19 Nov 2026)

**19 Nov update, de-identification:** after meeting the course professor (18 Nov), the plan changed: instead of waiting for MNJ sample data, give MNJ a ready tool and adapt it to their errors. Built and tested `deid/anchor_deid.py` (RSNA DICOM Anonymizer v19 rules plus guards: leaves out scouts and screenshots, clears the study description, scans every output file for the original identifiers, zips only safe images, writes a report, preview pictures and a blank coded patient sheet; the key to real patients stays in a separate private folder). Tested on two public I-SPY 1 patients (3,643 files) with fake identifiers planted: no planted identifier left, gaps between studies kept, ANCHOR's DCE loader reads identical volumes on 8/8 series; a name hidden in a series description is caught and held back. Known limits: not tested on Windows; text burned into diagnostic images cannot be detected automatically (the picture check is a manual step); the RSNA OCR tool caught only 6/15 realistic planted stamps, so it is not used. Ground truth: ask MNJ for a coded sheet (pCR, residual cancer burden, ER/PR/HER2, age, chemotherapy, surgery type), not for reports. **The email to MNJ is sent by the user after the tool is handed over; nothing was sent yet.** Self-test in `deid/selftest/`.

**State.** All experiments are done, the poster is **done and submitted** (`poster/ANCHOR_poster.pdf`; editable `.pptx`, `build_poster.py`, figures from `scripts/fig_poster.py`), and the FUTURE-AI trustworthiness work is finished as far as it can go without people or a hospital. Everything is committed and pushed; no Ada jobs are running. **The project is now waiting for MNJ** and for the final-report instructions.

- **FUTURE-AI** (BMJ 2025, 30 recommendations): mapping and roadmap in [reports/future_ai_checklist.md](../reports/future_ai_checklist.md) (11 done, 17 partial, 2 not done); documents in [docs/future_ai/](future_ai/README.md); analyses Y1 to Y6 and Y4b in [reports/INDEX.md](../reports/INDEX.md) §6b. Gaps were fixed where possible and each negative was re-checked before being reported. The frozen model and threshold were not changed. New code: `src/anchor/qc.py`, `audit_log.py`, `monitor.py`, `explain.py`; 17 new tests.
- **CNN explanation test on Ada** (Y4b, `reports/y4b_occlusion_faithfulness.md`): 4 parallel 1-GPU jobs, 60 calibration patients. Re-running needs the crops unpacked from `/share1` (only the patients you need; `/home2` is small) and `sbatch scripts/y4b_faithfulness_array.sbatch` from `~/anchor`.
- **MNJ:** the contact replied (13 Nov or just before): the goal is avoiding surgery in complete responders, patient data need ethics clearance with de-identification, and she asked for software that runs at MNJ with de-identification done there; she offered a CD of images. **Ekansh replied asking what exactly she needs (de-identification tool only, assumed) and for 3-5 sample studies exported as usual with identifiers replaced by fictitious values, plus the scanner make/model.** Waiting for her answer. **Plan:** build the de-identification tool only after the samples arrive; no patient-level data before ethics approval; the course coordinator and all professors stay copied on every email.

**Pending, in order**
1. **Final report** (due end of November): the paper is current (`paper/ANCHOR_report.pdf`, 22 pages incl. FUTURE-AI appendix). Waiting for the course's format, page limit and author list (the user will say when it arrives); then fit `paper/latex/anchor_report.tex`.
2. **MNJ follow-up** when she replies; then the de-identification tool when the sample data arrive (design notes in `docs/future_ai/regulatory_ethics_societal.md`).
3. **Weekly updates:** 1-3 are in the repo or the online deck; 4 and 5 were presented outside the repo (contents not recorded here). **Updates 6 and 7 are probably not needed** (the user, 13 Nov: the final report may be all that is required); the plan in the presentation map below is kept in case they are asked for.
4. **Public release (user, later):** make the GitHub repo and both HF repos public (HF data repo preferably gated), then update the "private ... on request" wording in the README and REPRODUCE.md.
5. **Open FUTURE-AI items** (people or hospital needed): DICOM de-identification tool, clinician interviews and usability test, ethics approval and data-sharing agreement, local validation, regulatory classification, scan-rescan repeatability.
6. Housekeeping done 13 Nov: the local branch `backup/pre-msg-rewrite` (old commit messages, never pushed) was deleted at the user's request.

## Earlier state (26 Oct 2026, kept for the record)

**State.**
- **All experiments are done** (rounds 1–5, incl. H1 automatic outline and H4 post-treatment segmenter). No Ada jobs running.
- **Final paper:** `paper/ANCHOR_report.pdf` (20 pages, LaTeX master `paper/latex/anchor_report.tex` + `refs.bib`, 43 DOI-verified references, single-paragraph abstract, repo link). Build: `latexmk -pdf` in `paper/latex`. Page-width figures: `python3 scripts/fig_paper.py`, `scripts/fig_evidence.py`, `scripts/fig_pipeline.py`, `scripts/fig_demo.py`.
- **Weekly decks:** update 1 (Beamer, `slides/update1/`), update 2 (online slide deck, outside the repo), **update 3 done 26 Oct** (Beamer, `slides/update3/main.pdf` + speaker script `slides/update3/speech.pdf`; slide figures from `python3 scripts/fig_slides.py [path/to/ISPY1_1128.npz]`). Accuracy-checked against the reports.
- **Backups:** Ada `/share1/$USER/anchor_backup_2026-10-20/` (10 archives, permanent) and private Hugging Face `datasets/Ekansh112/anchor-data` (same 10 archives, sha256-verified) + `Ekansh112/anchor-models` (frozen weights, model card). The laptop backup copy and `~/anchor_work` were deleted.
- Everything is committed and pushed.

**Pending (in order).**
1. **Update 4** (next week): Beamer like update 3, following the presentation map below: NACT-Pilot external test (E2), decision curves + re-split variance (from `reports/tier4_final.md`), recertification + online monitoring (A1), label-free transportability screen (A6). Its plan slide shows only week 5. Rules: each deck shows only that week's planned work, and nothing about MNJ goes in plans.
2. **MNJ:** contact Dr Mrunalini ("MRI Based Assessment of Chemo response"). **Email sent 27 Oct** by Ekansh, with the one-page outline [docs/mnj/project_outline.pdf](mnj/project_outline.pdf) (idea, approach, intended use; no results, the paper was deliberately not attached). It asks for feedback (is a biopsy-first pathway realistic at MNJ, acceptable miss share) and **aggregate** information only (subtype and age mix, pCR rate, scanner and DCE protocol, MRI timing / volume). Course rule: the course coordinator and **all course professors must be CC'd on every email with the POC** (always reply-all); POC contact is for progress, feedback and next-step guidance at her convenience, so accept a meeting if she offers one. Share progress with her gradually, in step with the weekly updates. If numbers arrive: compute an MNJ-adjusted threshold with the S2 / H8 mix weighting (`scripts/s2_subtype_mix.py`, `scripts/h8_age.py`) and check protocol compatibility. If she says MNJ does not biopsy after chemotherapy: expected (omission is trial-only worldwide; see Kuerer 2022, Pfob 2022, RESPONDER in the paper); frame ANCHOR as the imaging step that selects who is biopsied, and ask where an MRI response score would help most. Patient data only with ethics approval (protocol: `reports/h7_mnj_protocol.md`).
3. **Paper:** fit to the course format / page limit once known; confirm author list and partner line.
4. **Wording: done 11 Nov** in the README, paper (PDF rebuilt, 19 pages), the evidence / pipeline figures and the demo: "guarantee" and "certified" became target wording ("the threshold is set so the expected miss rate stays at a pre-set 10% target"). Experiment reports and pre-registrations keep their original wording on purpose (they are dated records). New text should use the target wording.
5. **Public release (user, later):** make the GitHub repo and both HF repos public (HF data repo preferably gated); then update the "private … on request" wording in README ("Data and weights") and REPRODUCE.md.
6. **Small fixes:** the 14 images in `reports/failures/` carry a misleading "nnU-Net red" title (crops have no nnU-Net mask); `scripts/render_failures.py` is fixed, but re-rendering needs the crops (on Ada: `tar xf` `crops_ispy2.tar` / `crops_ispy1.tar` from `/share1`). The local branch `backup/pre-msg-rewrite` (old commit messages) can be deleted.

**Done since 19 Oct (for the record):** H1 (automation acceptable), H4 (post-treatment segmenter fails), repo tidy (`docs/`, `scripts/cluster/`, `reports/archive/`, `report/` → `paper/`), reproducibility files and fresh-clone test, simple README, Claude mentions removed from files (history rewrite of old blobs left to the user), storage moves on Ada.

**Where things live.**
- **Code:** GitHub `the-ronnie/anchor-breast-mri` (private for now), branch `master`. Clone with `gh repo clone the-ronnie/anchor-breast-mri`; restore `data/` from `data_small.tar` + `data_extra.tar` (HF or `/share1`) to rerun analyses.
- **Laptop:** the working copy `~/Music/Topic in Ai/anchor-breast-mri` (path has spaces; the user may delete it, everything is on GitHub / backups). `~/anchor_work/nactenv` no longer exists: recreate an imaging env with `uv venv -p 3.12` + `requirements-imaging.txt` when needed. The system `python3` runs the analyses and the slide / paper figure scripts. Keep envs, downloads and `TMPDIR` out of `/tmp`, which is RAM.
- **Ada:**
  - Use the project account via `ssh ada2`. The project is at `~/anchor`; it is a copy, not a git clone, with the old flat script names (`scripts/ada_*.sbatch`; in git they are `scripts/cluster/*.sbatch`). Update scripts with `scp`.
  - The env `~/envs/anchor` works only on compute nodes. Submit jobs from `~/anchor`. `/home2` 66% full (18 GB free); bulky files are in `/share1` (never delete those archives).
- **Transfers:** big laptop ↔ Ada transfers only on the IIIT LAN; the VPN runs at about 0.1 MB/s. Patient-derived data goes to HF / OneDrive only by the user's own upload.
- **Ada gateway:** it resets connections after a burst of logins. Reuse one connection:

  ```bash
  ssh -o ControlMaster=auto -o ControlPath=~/.ssh/cm-ada2-%C -o ControlPersist=30m ada2
  ```

  In zsh, put the options in a bash array or write them out; zsh does not word-split `$VAR`.
- **Demo:** `python app/anchor_demo.py` (needs gradio), local page with 9 real cases (`app/demo_cases/*.anchor.npz`).
- **Presentations:** `slides/update1/` and `slides/update3/` (Beamer, metropolis, colours `1F4E79` / `2A9D8F`); update 2 is an online slide deck outside the repo.

**Presentation map** (7 weekly updates; redistributed 20 Oct to fit round 5). The pre-decided plan is the original map of 19 Oct (commit `31eb1f1`); each deck = recap + that week's planned work, and its plan slide shows only the next week; **update 7 is a best-of final deck** that re-uses the strongest slides of all updates for impact.

| Update | Theme | Content |
|---|---|---|
| 1 (12 Oct, done) | Proposal | Proposal, interim baselines, segmenter failure on 187 patients |
| 2 (done, 4 slides) | Building ANCHOR | Tiers 1–3: full cohort, baselines vs published, certified decision, segmenter study, Siamese CNN + fusion, Youden vs conformal |
| 3 (26 Oct, done: `slides/update3/`, Beamer) | Does it hold outside? | From the original 19 Oct map: Tier 4 one-shot I-SPY 1 test, subgroup audit (`scripts/fig_slides.py` → `slides/update3/fig/subgroup.png`), failure analysis of cleared cancers incl. C5 (RCB / relapse); plus a recap of weeks 1–2. Decision curves and re-split variance moved to update 4 (user, 26 Oct) |
| 4 | Deploying at a new hospital | E2 NACT-Pilot external test, decision curves and re-split variance, A1 recertification + online monitoring, A6 label-free transportability screen (4 items, as on the update-3 plan slide). No MNJ content |
| 5 | Four visits and segmentation (+ deployment items moved from 4) | C1 registration-QC deferral, A4 false-omission rate, A5 biopsy pathway; B3 segmentation-shift curve, B1 / B2 phenotypes, B4 staged 12-week rule + H3 robustness, v2 (pre-registered) with E9 "split luck" and G7, B5 four-visit CNN, **H4 post-treatment segmenter** |
| 6 (probably not needed, 13 Nov) | Robustness and honesty | A3 / C3 / E3 / H2 subgroups, X8 synthetic shifts, P4 abbreviated protocol, **R1 ANCHOR vs radiologist**, X5 / X5b interpretability, H6 prognosis, negatives (A2, A7, B5, X6, N10, C3b, D3), F1 statistics + numbers audit |
| 7 (final; probably not needed, 13 Nov: final report only) | The whole story | Problem → the miss-rate target in one picture (evidence plot) → pipeline on a real patient (`fig_pipeline.png`) → **live demo** → three headline findings (segmenters fail after chemo; ANCHOR + radiologist 2/82; fully automatic) → how a new hospital adopts it (H7) → honest limits (NPV ≈ 0.7, uneven subgroups) → future work |

## What the project shows (19 Oct)

**Holds up:**
1. **The certified rule-out works and transfers.**
   - CRC at α = 10% held on the I-SPY 2 test split (0.052), on I-SPY 1 (0.098, CI 0.043–0.183) and on NACT-Pilot (0/41).
   - Over 200 re-splits the mean FNR equals α.
   - A standard Youden cutoff would miss 31% of cancers.
2. **Segmenters fail after chemotherapy.** The MAMA-MIA nnU-Net calls "tumour" in 90–93% of pCR patients at T3; its Dice against FTV collapses from 0.64 to 0.008 across visits. ANCHOR models the tumour bed instead.
3. **It matches current practice.**
   - At equal yield, ANCHOR misses as many residual cancers as a radiologic complete response.
   - Requiring both to agree misses 2/82 (NPV 0.82) and its miss rate is bounded by ANCHOR's (R1).
4. **The deployment toolkit works:**
   - local recertification needs about 30 labelled patients (A1);
   - an anytime-valid monitor (A1);
   - a label-free subtype-mix correction (S2);
   - registration-QC deferral (C1);
   - the staged 12-week rule, which held on 3 cohorts (B4, v2, G7).
5. **It is robust to acquisition shifts:**
   - synthetic noise, blur, resolution, enhancement and timing shifts never push the miss rate above target (X8);
   - the abbreviated protocol (no late phase) keeps the miss rate within target (P4).

**Weak or limited:**
- **NPV is about 0.7**, so the rule is a triage to biopsy, not an omission rule. The misses are mostly RCB II–III (C5).
- **Protection is uneven.** TN / HER2+ patients and Siemens / Philips scanners are protected less well (A3, C3, E3). Per-group thresholds cost most of the yield, and no subgroup has enough residual cases for a precise FNR (F1).
- **Image models add AUROC, not certified yield.** This holds for the Siamese CNN, the four-visit CNN (B5), MedicalNet initialisation (X6) and decision-focused training (A2). It is consistent with LIMA.
- **Trajectory features do not robustly raise yield** (E9: +0.6 points over 200 re-splits). v2's +10 points on the frozen test split was split luck.
- **A single split is a weak signal.** Certified yield varies 23–52% across re-splits of 175 patients.
- **External evidence is narrow.** Both external cohorts come from the UCSF / I-SPY network.

**Negative results (reported as such):**
- A2 (decision-focused loss);
- A7 (subtype-specific models);
- B5 (four-visit CNN);
- X6 (pretraining);
- N10 (new-enhancement flag);
- C3b (harmonisation, unsafe as a default);
- E1 (QIN-Breast unusable).

## Results (each row links its summary)

### Core pipeline and validation
| Item | Result |
|---|---|
| Tiers 1–3 ([tier1](../reports/tier1_gate.md), [tier2](../reports/tier2_gate.md), [tier3](../reports/tier3_gate.md)) | 865/865 processed. Baselines reproduce the published ones (test 0.717 vs 0.70; 0.784 vs 0.81, our T0 / T3 re-implementation). ANCHOR-tab test FNR 0.070, 37% of pCR cleared. ANCHOR (fused) cal 0.786 (p = 0.04 vs B2), frozen (tag `tier3-freeze`) |
| Tier 4 I-SPY 1 ([external](../reports/tier4_external.md), [final](../reports/tier4_final.md)) | One-shot: AUROC 0.847, FNR 0.098 (0.043–0.183), 60% of pCR cleared. BPE models broke (0.22–0.23). 14 failures catalogued |
| **E2** NACT-Pilot ([e2_summary.md](../reports/e2_summary.md)) | Pre-registered: 0/41 missed (CI 0–0.086) for ANCHOR; only 5 pCR, so no yield estimate |
| **G7** v2 on NACT ([g7_summary.md](../reports/g7_summary.md)) | Pre-registered: v2 1/41 missed; TN guard same on NACT (costs 5 cal points); staged rule 1/41 |
| **R1** radiologist ([r1_summary.md](../reports/r1_summary.md)) | Matched yield: 6/82 misses each; both agree: 2/82, NPV 0.82; automated volume change beats radiologist diameter change at T1 / T2 |
| **F1** statistics ([f1_summary.md](../reports/f1_summary.md)) | v2 vs frozen p = 0.21; under-confident (slope 1.3–1.7); external miss rate within target only up to α = 0.10; subgroup FNRs descriptive (≥ 62 residual cases needed for a 0.20 bound) |
| **H2 / H3** ([h2_h3_summary.md](../reports/h2_h3_summary.md)) | Pre-registered, 200 re-splits. Staged 12-week rule robust (FNR 0.096, 10% of pCR certified at T2, yield −0.1). Treatment class matters through subtype (HER2-targeted 0.16; immunotherapy 0/33 held out); **age ≥ 60 a new weak spot (0.16) not explained by subtype**; Asian 0.17 (37 residual, partly HER2-enriched); Black 0.07 |
| **H8** women ≥ 60 ([h8_summary.md](../reports/h8_summary.md)) | Pre-registered. Smaller residual tumours (bed residue 0.25 vs 0.52 mL) and lower BPE, so lower scores. Age-mix-weighted CRC (label-free) keeps FNR ≤ 0.10 in older populations (pooled 0.104–0.108); within-group weakness remains |
| **H1** automatic outline ([h1_summary.md](../reports/h1_summary.md)) | Pre-registered. nnU-Net T0 outline instead of expert (Dice 0.83–0.86): drop-in frozen ANCHOR cal FNR 0.097, 32% vs 33% cleared; I-SPY 1 8/82 missed (same as expert), NACT 2/41. All criteria met: no expert outline needed |
| **H4** post-treatment segmenter ([h4_summary.md](../reports/h4_summary.md)) | Pre-registered. nnU-Net trained on 517 T3 scans (FTV label): still calls "tumour" in 95% of pCR (MAMA-MIA 93%), Dice vs FTV 0.09, AUROC 0.595, 12% cleared vs 17% bed residue / 33% ANCHOR. Cause: FTV itself > 0.1 mL in 66% of pCR. Not converged at 250 epochs. Both criteria failed: the tumour bed stays |
| **H6** prognosis ([h6_summary.md](../reports/h6_summary.md)) | Negative: ANCHOR score not prognostic for I-SPY 1 RFS (HR 1.00 per SD, C 0.51; also within residual disease); RCB is (C 0.64) |
| **H7** MNJ validation protocol ([h7_mnj_protocol.md](../reports/h7_mnj_protocol.md)) | Document: mix weighting → recertify after about 30 patients → monitor; radiologist second reader; about 62 residual cases (80–90 patients) for an upper bound of 0.20 |
| Numbers audit ([audit_2026-10-19.md](../reports/audit_2026-10-19.md)) | 35 scripts re-run: tables reproduce; 27/27 headline numbers verified |
| **E9** re-splits ([e9_summary.md](../reports/e9_summary.md)) | Pre-registered, 200 re-splits: trajectory gain +0.6 points; yield range 23–52%; mean FNR = α |

### Deployment and the miss-rate target
| Item | Result |
|---|---|
| **A1** recertification + monitoring ([a1_summary.md](../reports/a1_summary.md)) | About 20–30 labelled local patients restore a broken miss rate (0.22 → 0.085); the monitor flags a miss rate above target within about 70 patients |
| **A6** transportability ([a6_summary.md](../reports/a6_summary.md)) | A label-free screen keeps the miss rate within target but over-flags definition-shifted features |
| **A4** false-omission ([a4_summary.md](../reports/a4_summary.md)) | NPV ≥ 0.85–0.90 is reachable only for 4–9% of pCR patients; breaks under shift |
| **A5** biopsy pathway ([a5_summary.md](../reports/a5_summary.md)) | ANCHOR + 50%-sensitive biopsy: 2–4% pathway miss, 13–21 biopsies / 100, sparing 10–15 surgeries / 100 |
| **A8** three-way decision ([a8_summary.md](../reports/a8_summary.md)) | Joint LTT control valid; the high-probability rule transfers (I-SPY 1 0.073) |
| **A3** per-subtype ([a3_summary.md](../reports/a3_summary.md)) | Mondrian + OOF calibration works inside I-SPY 2 (14% cleared) but does not transfer |
| **S2** subtype mix ([s2_summary.md](../reports/s2_summary.md)) | Pre-registered: mix shift pushes FNR to 0.11–0.12; label-free mix weighting restores ≤ 0.10 for ≤ 4 points; the I-SPY 1 shortfall is within-subtype |
| **C1** registration QC ([c1_summary.md](../reports/c1_summary.md)) | Defer if warped-VOI Dice < 0.1: I-SPY 1 FNR 0.098 → 0.073 |
| **C3 / E3 / C3b** vendor, site, harmonisation ([c3](../reports/c3_summary.md), [e3](../reports/e3_c3b_summary.md)) | GE protected (0.05–0.06), Siemens / Philips not (0.14–0.17); site collections transfer; harmonisation fixes BPE on I-SPY 1 but hurts NACT |
| **C6** deferral signals ([c6_d3_summary.md](../reports/c6_d3_summary.md)) | Seed disagreement (I-SPY 2) and registration failure (I-SPY 1); no universal signal |
| **C5** RCB / RFS ([c5_summary.md](../reports/c5_summary.md)) | 6/8 I-SPY 1 misses are RCB II–III, 4 relapsed |

### Four-visit study and v2
| Item | Result |
|---|---|
| **B1–B4** ([b_summary.md](../reports/b_summary.md)) | 865/865, 0 errors. Segmenter false tumour in pCR 100 → 96 → 93 → 90% across visits; 4 trajectory phenotypes (9–46% pCR); the joint staged rule certifies 18% of pCR at 12 weeks (cal halves; 10% on test). The yield gain from trajectory features was **not** confirmed by E9 |
| **B5** four-visit CNN ([b5_summary.md](../reports/b5_summary.md)) | No gain over its T0 + T3 control; transfers worse (I-SPY 1 0.64) |
| **ANCHOR v2** ([v2_summary.md](../reports/v2_summary.md), [post hoc](../reports/v2_posthoc.md)) | Pre-registered. Miss rate within target on I-SPY 2 test (0.061), I-SPY 1 (0.134, CI includes 0.10) and NACT (1/41). Its +10-point test yield gain was split luck (E9); the extra I-SPY 1 misses are TN |
| **N10** new-enhancement flag ([n10_summary.md](../reports/n10_summary.md)) | Pre-registered negative: not a marker of residual disease |
| **D3** diffusion ([c6_d3_summary.md](../reports/c6_d3_summary.md)) | ACRIN-6698 (231): no overall gain; TN 0.74 → 0.78 |

### Trustworthiness (FUTURE-AI, 13 Nov; post hoc, descriptive)
| Item | Result |
|---|---|
| **Y5** sensitivity / specificity ([y5_sens_spec.md](../reports/y5_sens_spec.md)) | Test: sensitivity 94.8% (89.0-98.1), specificity 31.7% (20.3-45.0), NPV 0.76. I-SPY 1: 90.2% (81.7-95.7), 60.0% (40.6-77.3), 0.69. Youden cut-off on test: sensitivity 71.3% |
| **Y1 / Y1b** fairness ([y1](../reports/y1_fairness.md), [y1b](../reports/y1b_fairness_guards.md)) | With one pooled threshold TPR is lowest in triple-negative (83%), age 60+ (81%), Philips / Siemens (85%); specificity is lowest in HR+/HER2- (16%). Guards beat a matched pooled threshold by 2-3 points at best; a pooled alpha of 0.06 brings every analysed group to about 89% TPR at 26% specificity (from 45%) |
| **Y2 / Y2b / Y2c** uncertainty and confidence ([y2](../reports/y2_uncertainty_confidence.md), [y2b](../reports/y2b_uncertainty_signals.md), [y2c](../reports/y2c_calibration_transfer.md)) | Under-confidence is significant only on the I-SPY 2 hold-out (slope 1.40, CI 1.10-1.84); seed averaging is not the cause. No label-free signal shown to detect wrong clearances (pooled AUROC 0.45-0.54). A local intercept update fixes calibration-in-the-large (+0.46 to +0.04 with 40 patients) |
| **Y3 / Y3b** robustness ([y3](../reports/y3_robustness.md), [y3b](../reports/y3b_robustness_fixes.md)) | FTV errors up to 30% tolerated (+1.2 points). SER / washout +0.2 raises the I-SPY 1 miss rate to 25.6%; the no-late-phase variant stays at 12.2% at the same AUROC; local recertification restores it (7-9% with 30-70 patients). Missing bed: fine for single failures (defer), unsafe if absent for everyone |
| **Y4** explainability ([y4](../reports/y4_explainability.md)) | Tabular explanation exact, covers R² 0.96 of the fused logit; feature-level top-3 stability 0.69, group-level 0.79 |
| **Y4b** CNN occlusion faithfulness ([y4b](../reports/y4b_occlusion_faithfulness.md)) | 60 calibration patients: deleting the top-ranked cubes lowers P(residual) 0.109 more than random cubes (95% CI 0.087-0.131), better than random in 60 of 60 patients; the tumour bed is 2.8% of the slab and carries 34% of the importance (about 12x). Shows faithfulness to the network, not clinical correctness |
| **Y6** quality control ([y6](../reports/y6_qc_validation.md)) | DEFER rules fire for 1.4% of in-distribution patients; on I-SPY 1 they remove 2 of 8 misses for 1 pCR patient (reproduces C1). One rule (sphericity above 1) was wrong and fixed |

### Models, robustness, interpretability
| Item | Result |
|---|---|
| **A2** decision-focused training ([a2_summary.md](../reports/a2_summary.md)) | No yield gain |
| **A7** subtype-aware models ([a7_summary.md](../reports/a7_summary.md)) | Trades misses between subtypes; worse transfer |
| **C7** learning curve ([c7_summary.md](../reports/c7_summary.md)) | The tabular model saturates by about 200 patients; external FNR stabilises with more data |
| **C2** bed margin ([c2_summary.md](../reports/c2_summary.md)) | 0–10 mm: 31–38% cleared; miss rate within target on I-SPY 1 at every margin |
| **X6 / P4** ([x6_p4_summary.md](../reports/x6_p4_summary.md), [p4 tabular](../reports/p4_abbreviated.md)) | MedicalNet init: no gain. Abbreviated protocol (no late phase): same cal performance, miss rate within target externally |
| **X8** synthetic shifts ([x8_summary.md](../reports/x8_summary.md)) | FNR ≤ 0.096 under 13 perturbations; degradation makes ANCHOR more conservative |
| **X5 / X5b** interpretability ([x5_summary.md](../reports/x5_summary.md), [x5b_summary.md](../reports/x5b_summary.md)) | Tabular yield comes from bed / persistence features. CNN: **occlusion** shows the score depends on the tumour bed (19–29% of sensitivity in 1–3% of volume; top region on the residual enhancement); **Grad-CAM (layer4, 16 mm cells) was unfaithful** and is withdrawn from figures and the demo; misses look like responders |
| **E1** QIN-Breast ([e1_qin_feasibility.md](../reports/e1_qin_feasibility.md)) | Unusable: no receptor status, last scan not always pre-surgery, no DCE masks |
| Demo ([app/anchor_demo.py](../app/anchor_demo.py)) | Step-by-step pipeline replay on 9 real cases; live α slider; stages are saved pipeline outputs (noted on screen) |

## Tiers

| Tier | State |
|---|---|
| 0 Pre-flight | Done, GO (`e164061`) |
| 1 Data + baselines | Done, gate passed (`8921d1e`) |
| 2 Rule-out + segmentation shift | Done, gate passed (`bebd74e`) |
| 3 ANCHOR deep | Done, frozen (tag `tier3-freeze`); "good" criterion (TN and HER2+ yield over B2) not met |
| 4 External (I-SPY 1) | Done (14 Oct) |
| Rounds 1–4 (16–19 Oct) | Done: 28 summaries in `reports/*_summary.md` |

## Infrastructure notes
- Data restored on the project Ada account from the OneDrive backup (`scripts/cluster/restore_backup.sh`, sha256 verified). The Tier 1 / Tier 3 scripts reproduce the committed predictions.
- Pipeline fixes:
  - nnU-Net weights are unpacked privately, then renamed (shards on one node raced).
  - ANTs transforms are deleted per patient (they filled the laptop's RAM-backed `/tmp`).
- **Pipelines run:**
  - **Frozen T0 / T3:** I-SPY 2, I-SPY 1, NACT (laptop CPU, `--no-nnunet`).
  - **Four-visit (`anchor.longitudinal`):** I-SPY 2 865/865, I-SPY 1 121/121, NACT 64/64. All with 0 errors and identical shared T0 / T3 features.
- **Storage (20 Oct):** Ada `/home2` 72% full after moving crops (13.9 GB) and experiment checkpoints (3.3 GB) to `/share1/$USER/anchor_backup_2026-10-20/`, verified by file count + sha256; restore commands in ADA_SETUP §3. The Ada copy (`~/anchor`) still has the old flat script names (`scripts/ada_*.sbatch`); in git they are now `scripts/cluster/*.sbatch` (same content). Copy the new folder over before the next submission.
- **Third-party reproducibility test (20 Oct):** fresh GitHub clone + `data_small.tar` + `data_extra.tar` → `bash scripts/reproduce_analyses.sh`: 36 / 36 analysis scripts run; all report tables match except benign float noise, one pandas-3 row (3 patients with missing age) and the known Tier 2 snapshot (details in REPRODUCE.md).
- **Saved-weight scoring** reproduces the training runs to 3e-8 (`score_external_deep.py`, `score_external_long.py`).
- **Test / outcome accesses** are all logged in `reports/test_access_log.csv`: 22 entries (Tier gates, I-SPY 1 unlock, NACT ×2, v2, B5, v2 post hoc, R1, S2, F1, P4, X6 / P4, G7, E9, N10). The I-SPY 2 test split has been used for gates, v2 and B5. New work should use cal, re-splits, external cohorts or simulation.

## Decisions made (don't revisit without reason)
- **Positive class** = residual disease (non-pCR); pCR = ypT0/is ypN0.
- **Eligibility:** VOLSER analysis masks at T0 and T3. **FTV** = analysis-mask value 0; VOI = bit 32 clear.
- **Features:**
  - PE / SER are recomputed from the DCE phases.
  - LD is measured on the largest FTV component.
  - BPE is a proxy (non-background tissue more than 10 mm outside the VOI). It does not replicate the published BPE and is excluded from ANCHOR-tab-core.
- **Tumour bed** = expert T0 mask warped by ANTs SyNRA, dilated 5 mm.
- **Crops:** 96³ at 1 mm (frozen); 64³ at 1.5 mm (four-visit). Both are in T3 space.
- **Frozen reference model:** ANCHOR (fused) = ANCHOR-tab-core + Siamese. No variant has beaten it (v2, B5, X6, P4, A2, A7).
- **Pre-registration first** for any new external or test analysis; anything after a look is labelled post hoc.

## Open issues / risks
| Issue | Note |
|---|---|
| Uneven protection | TN / HER2+ and non-GE scanners (A3, C3, E3, S2); per-group thresholds cost most of the yield |
| NPV about 0.7 | Triage to biopsy, not omission (A4, A5, C5, R1) |
| External evidence | Both external cohorts are UCSF / I-SPY network; QIN unusable (E1) |
| Split variance | Single-split yield comparisons are weak (E9); the report should lead with the miss-rate target and re-split / external evidence |
| Logistics | Course talk dates and report format still to confirm (report due end of November) |
