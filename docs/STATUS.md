# STATUS (last updated Mon 19 Oct 2026, 21:30 IST)

**Owner from 16 Oct: Ekansh.** Ekansh owns all remaining work; Rohan did Tiers 0–4 on 12–14 Oct (see [HANDOFF_NOTES.md](history/HANDOFF_NOTES.md)). The formal report is due **end of November 2026**. MNJ data is not expected, and nothing depends on it.

**Other docs:**
- [README.md](../README.md): overview, how to reproduce, demo.
- [CHECKLIST.md](CHECKLIST.md): item by item.
- [FUTURE_WORK_REVIEW.md](FUTURE_WORK_REVIEW.md): menu, review and next round.
- [ADA_SETUP.md](ADA_SETUP.md): cluster setup and lessons.
- [reports/DATA_CARD.md](../reports/DATA_CARD.md).
- [reports/reporting_checklists.md](../reports/reporting_checklists.md): TRIPOD+AI / CLAIM.
- Proposal PDF in `docs/`.

## ▶ Resume here (19 Oct)

**State (19 Oct, 21:30).**
- Rounds 1–4 are finished.
- Round 5 done: H1 (automation), H4 (post-treatment segmenter), H2 / H3, H6, H7, H8, X5b (occlusion vs Grad-CAM), report draft v1 (figures, related work, verified references), numbers audit.
- Everything is committed. **Commit `d7ce45f` (pipeline-figure titles + demo code switched to occlusion) may not be pushed yet** (network dropped): run `git push`.

**Pending (pick up in this order).** All experiments done (21 Oct 02:30); no Ada jobs running.
1. ~~H1 automation audit~~ **Done 20 Oct:** fully automatic pipeline acceptable on all pre-registered criteria ([h1_summary.md](../reports/h1_summary.md)); report §5.12 filled.
2. ~~H4 post-treatment segmenter~~ **Done 21 Oct:** fails both pre-registered criteria (95% of pCR called "tumour"; yield 12% vs 17% bed residue), so the tumour-bed approach stays ([h4_summary.md](../reports/h4_summary.md)); report §5.2 filled. Trained model saved to `~/anchor/models/h4` and `/share1/.../models_h4.tar`.
3. ~~Demo occlusion maps~~ **Done 19 Oct:** all 9 demo cases show occlusion maps (5 seeds) instead of Grad-CAM; X5b updated with the 9-case table.
4. **Repo tidy and storage (20 Oct, in progress).** Done: planning docs moved to `docs/` (`docs/CHECKLIST.md`, `docs/FUTURE_WORK_REVIEW.md`, `docs/PROJECT_PLAN.md`; handoff notes in `docs/history/`), Ada job scripts to `scripts/cluster/`, superseded reports to `reports/archive/`, new [reports/INDEX.md](../reports/INDEX.md); Ada crops + experiment checkpoints moved to `/share1` (see [ADA_SETUP.md](ADA_SETUP.md) §3). Next: final model weights and the demo to a private Hugging Face model repo / Space, uploaded from the laptop with the existing HF login (no HF token on Ada).
5. **Professional report: v2 done 21 Oct** — `paper/ANCHOR_report.pdf` (19 pages; LaTeX master `paper/latex/anchor_report.tex` + `refs.bib` with 43 references verified by DOI; build with `latexmk -pdf` in `paper/latex`). Structured as a paper: problem formulation, formal CRC proposition and extensions (mix-weighted CRC, e-process, staged rule), cohort table, results by question, robustness / deployment / negative-results tables, discussion (why yield is bounded, clinical and methodological implications, adoption, limitations). Figure 1 = two-row pipeline figure (`scripts/fig_pipeline.py` → `paper/figures/fig_pipeline_paper.png`). All other report figures are page-width redraws at 300 dpi from saved outputs: `python scripts/fig_paper.py` (cohort flow, segmentation shift, recertification, trajectories, occlusion) and `scripts/fig_evidence.py` (writes `paper/figures/print/evidence.png` too); the demo figure is rendered at print resolution (`ANCHOR_DEMO_DPI=300`, `scripts/fig_demo.py`). Tables use 1.25 row height with light rules between rows (`\rowrule`). The LaTeX file is now the master; `paper/ANCHOR_report_draft.md` is the older working draft. Open: course format / page limit and author list to confirm.

**Where things live.**
- **Code:** GitHub `the-ronnie/anchor-breast-mri`, branch `master`.
- **Laptop working copy:** `~/Music/Topic in Ai/anchor-breast-mri`. Quote the path: it has spaces.
- **Laptop environments:**
  - `~/anchor_work/nactenv` (Python 3.12: ANTsPy, idc-index, gradio, xlrd) for imaging, the demo and anything reading the NACT `.xls`;
  - the system `python3` for the CPU analyses.
  - Keep envs, downloads and `TMPDIR` out of `/tmp`, which is RAM. Cap heavy jobs with `systemd-run --user --property=MemoryMax=…`.
- **Ada:**
  - Use the project account via `ssh ada2`. The project is at `~/anchor`; it is a copy, not a git clone, so update scripts with `scp`.
  - The env `~/envs/anchor` works only on compute nodes.
  - Submit jobs from `~/anchor`. The QoS allows 4 jobs at a time.
- **Transfers:** big laptop ↔ Ada transfers only on the IIIT LAN; the VPN runs at about 0.1 MB/s.
- **Ada gateway:** it resets connections (`kex_exchange_identification: Connection reset`) after a burst of logins. Reuse one connection:

  ```bash
  ssh -o ControlMaster=auto -o ControlPath=~/.ssh/cm-ada2-%C -o ControlPersist=30m ada2
  ```

  In zsh, put the options in a bash array or write them out; zsh does not word-split `$VAR`.
- **Demo:** run `~/anchor_work/nactenv/bin/python app/anchor_demo.py`, which opens a local page. It holds 9 real cases (`app/demo_cases/*.anchor.npz`). Rebuild them with `sbatch scripts/cluster/demo_export.sbatch` on Ada, copy `data/demo_run` back, then run `python3 scripts/demo_build.py`.
- **Presentations:** the week 2 deck "ANCHOR project update 2" is an online slide deck kept outside the repo (link with the user).

**Presentation map** (7 weekly updates; redistributed 20 Oct to fit round 5). The pre-decided plan is the original map of 19 Oct (commit `31eb1f1`); each deck = recap + that week's planned work, and its plan slide shows only the next week; **update 7 is a best-of final deck** that re-uses the strongest slides of all updates for impact.

| Update | Theme | Content |
|---|---|---|
| 1 (12 Oct, done) | Proposal | Proposal, interim baselines, segmenter failure on 187 patients |
| 2 (done, 4 slides) | Building ANCHOR | Tiers 1–3: full cohort, baselines vs published, certified decision, segmenter study, Siamese CNN + fusion, Youden vs conformal |
| 3 (26 Oct, done: `slides/update3/`, Beamer) | Does it hold outside? | From the original 19 Oct map: Tier 4 one-shot I-SPY 1 test, subgroup audit (`scripts/fig_slides.py` → `slides/update3/fig/subgroup.png`), failure analysis of cleared cancers incl. C5 (RCB / relapse); plus a recap of weeks 1–2. Decision curves and re-split variance moved to update 4 (user, 26 Oct) |
| 4 | Deploying at a new hospital | E2 NACT-Pilot external test, decision curves and re-split variance, A1 recertification + online monitoring, A6 label-free transportability screen (4 items, as on the update-3 plan slide). No MNJ content |
| 5 | Four visits and segmentation (+ deployment items moved from 4) | C1 registration-QC deferral, A4 false-omission rate, A5 biopsy pathway; B3 segmentation-shift curve, B1 / B2 phenotypes, B4 staged 12-week rule + H3 robustness, v2 (pre-registered) with E9 "split luck" and G7, B5 four-visit CNN, **H4 post-treatment segmenter** |
| 6 | Robustness and honesty | A3 / C3 / E3 / H2 subgroups, X8 synthetic shifts, P4 abbreviated protocol, **R1 ANCHOR vs radiologist**, X5 / X5b interpretability, H6 prognosis, negatives (A2, A7, B5, X6, N10, C3b, D3), F1 statistics + numbers audit |
| 7 (final) | The whole story | Problem → the guarantee in one picture (evidence plot) → pipeline on a real patient (`fig_pipeline.png`) → **live demo** → three headline findings (segmenters fail after chemo; ANCHOR + radiologist 2/82; fully automatic) → how a new hospital adopts it (H7) → honest limits (NPV ≈ 0.7, uneven subgroups) → future work |

## What the project shows (19 Oct)

**Holds up:**
1. **The certified rule-out works and transfers.**
   - CRC at α = 10% held on the I-SPY 2 test split (0.052), on I-SPY 1 (0.098, CI 0.043–0.183) and on NACT-Pilot (0/41).
   - Over 200 re-splits the mean FNR equals α.
   - A standard Youden cutoff would miss 31% of cancers.
2. **Segmenters fail after chemotherapy.** The MAMA-MIA nnU-Net calls "tumour" in 90–93% of pCR patients at T3; its Dice against FTV collapses from 0.64 to 0.008 across visits. ANCHOR models the tumour bed instead.
3. **It matches current practice.**
   - At equal yield, ANCHOR misses as many residual cancers as a radiologic complete response.
   - Requiring both to agree misses 2/82 (NPV 0.82) and inherits the guarantee (R1).
4. **The deployment toolkit works:**
   - local recertification needs about 30 labelled patients (A1);
   - an anytime-valid monitor (A1);
   - a label-free subtype-mix correction (S2);
   - registration-QC deferral (C1);
   - the staged 12-week rule, which held on 3 cohorts (B4, v2, G7).
5. **It is robust to acquisition shifts:**
   - synthetic noise, blur, resolution, enhancement and timing shifts never break the guarantee (X8);
   - the abbreviated protocol (no late phase) keeps the guarantee (P4).

**Weak or limited:**
- **NPV is about 0.7**, so the rule is a triage to biopsy, not an omission rule. The misses are mostly RCB II–III (C5).
- **Protection is uneven.** TN / HER2+ patients and Siemens / Philips scanners are protected less well (A3, C3, E3). Per-group guarantees cost most of the yield, and no subgroup has enough residual cases for a precise FNR (F1).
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
| **F1** statistics ([f1_summary.md](../reports/f1_summary.md)) | v2 vs frozen p = 0.21; under-confident (slope 1.3–1.7); external guarantee only up to α = 0.10; subgroup FNRs descriptive (≥ 62 residual cases needed for a 0.20 bound) |
| **H2 / H3** ([h2_h3_summary.md](../reports/h2_h3_summary.md)) | Pre-registered, 200 re-splits. Staged 12-week rule robust (FNR 0.096, 10% of pCR certified at T2, yield −0.1). Treatment class matters through subtype (HER2-targeted 0.16; immunotherapy 0/33 held out); **age ≥ 60 a new weak spot (0.16) not explained by subtype**; Asian 0.17 (37 residual, partly HER2-enriched); Black 0.07 |
| **H8** women ≥ 60 ([h8_summary.md](../reports/h8_summary.md)) | Pre-registered. Smaller residual tumours (bed residue 0.25 vs 0.52 mL) and lower BPE, so lower scores. Age-mix-weighted CRC (label-free) keeps FNR ≤ 0.10 in older populations (pooled 0.104–0.108); within-group weakness remains |
| **H1** automatic outline ([h1_summary.md](../reports/h1_summary.md)) | Pre-registered. nnU-Net T0 outline instead of expert (Dice 0.83–0.86): drop-in frozen ANCHOR cal FNR 0.097, 32% vs 33% cleared; I-SPY 1 8/82 missed (same as expert), NACT 2/41. All criteria met: no expert outline needed |
| **H4** post-treatment segmenter ([h4_summary.md](../reports/h4_summary.md)) | Pre-registered. nnU-Net trained on 517 T3 scans (FTV label): still calls "tumour" in 95% of pCR (MAMA-MIA 93%), Dice vs FTV 0.09, AUROC 0.595, 12% cleared vs 17% bed residue / 33% ANCHOR. Cause: FTV itself > 0.1 mL in 66% of pCR. Not converged at 250 epochs. Both criteria failed: the tumour bed stays |
| **H6** prognosis ([h6_summary.md](../reports/h6_summary.md)) | Negative: ANCHOR score not prognostic for I-SPY 1 RFS (HR 1.00 per SD, C 0.51; also within residual disease); RCB is (C 0.64) |
| **H7** MNJ validation protocol ([h7_mnj_protocol.md](../reports/h7_mnj_protocol.md)) | Document: mix weighting → recertify after about 30 patients → monitor; radiologist second reader; about 62 residual cases (80–90 patients) for an upper bound of 0.20 |
| Numbers audit ([audit_2026-10-19.md](../reports/audit_2026-10-19.md)) | 35 scripts re-run: tables reproduce; 27/27 headline numbers verified |
| **E9** re-splits ([e9_summary.md](../reports/e9_summary.md)) | Pre-registered, 200 re-splits: trajectory gain +0.6 points; yield range 23–52%; mean FNR = α |

### Deployment and guarantees
| Item | Result |
|---|---|
| **A1** recertification + monitoring ([a1_summary.md](../reports/a1_summary.md)) | About 20–30 labelled local patients restore the broken guarantee (0.22 → 0.085); the monitor flags a broken guarantee within about 70 patients |
| **A6** transportability ([a6_summary.md](../reports/a6_summary.md)) | A label-free screen keeps the guarantee but over-flags definition-shifted features |
| **A4** false-omission ([a4_summary.md](../reports/a4_summary.md)) | NPV ≥ 0.85–0.90 is reachable only for 4–9% of pCR patients; breaks under shift |
| **A5** biopsy pathway ([a5_summary.md](../reports/a5_summary.md)) | ANCHOR + 50%-sensitive biopsy: 2–4% pathway miss, 13–21 biopsies / 100, sparing 10–15 surgeries / 100 |
| **A8** three-way decision ([a8_summary.md](../reports/a8_summary.md)) | Joint LTT guarantee valid; the high-probability rule transfers (I-SPY 1 0.073) |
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
| **ANCHOR v2** ([v2_summary.md](../reports/v2_summary.md), [post hoc](../reports/v2_posthoc.md)) | Pre-registered. Guarantee held on I-SPY 2 test (0.061), I-SPY 1 (0.134, CI includes 0.10) and NACT (1/41). Its +10-point test yield gain was split luck (E9); the extra I-SPY 1 misses are TN |
| **N10** new-enhancement flag ([n10_summary.md](../reports/n10_summary.md)) | Pre-registered negative: not a marker of residual disease |
| **D3** diffusion ([c6_d3_summary.md](../reports/c6_d3_summary.md)) | ACRIN-6698 (231): no overall gain; TN 0.74 → 0.78 |

### Models, robustness, interpretability
| Item | Result |
|---|---|
| **A2** decision-focused training ([a2_summary.md](../reports/a2_summary.md)) | No yield gain |
| **A7** subtype-aware models ([a7_summary.md](../reports/a7_summary.md)) | Trades misses between subtypes; worse transfer |
| **C7** learning curve ([c7_summary.md](../reports/c7_summary.md)) | The tabular model saturates by about 200 patients; external FNR stabilises with more data |
| **C2** bed margin ([c2_summary.md](../reports/c2_summary.md)) | 0–10 mm: 31–38% cleared; guarantee holds on I-SPY 1 at every margin |
| **X6 / P4** ([x6_p4_summary.md](../reports/x6_p4_summary.md), [p4 tabular](../reports/p4_abbreviated.md)) | MedicalNet init: no gain. Abbreviated protocol (no late phase): same cal performance, guarantee held externally |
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
| Uneven protection | TN / HER2+ and non-GE scanners (A3, C3, E3, S2); per-group guarantees cost most of the yield |
| NPV about 0.7 | Triage to biopsy, not omission (A4, A5, C5, R1) |
| External evidence | Both external cohorts are UCSF / I-SPY network; QIN unusable (E1) |
| Split variance | Single-split yield comparisons are weak (E9); the report should lead with guarantees and re-split / external evidence |
| Logistics | Course talk dates and report format still to confirm (report due end of November) |
