# STATUS (last updated Fri 16 Oct 2026, 23:00 IST)

**Owner from 16 Oct: Ekansh** (all remaining work). Rohan's handoff: [HANDOFF_NOTES.md](HANDOFF_NOTES.md). Tiers 0–4 below are Rohan's (12–14 Oct).

Read this first when resuming. Details are in [CHECKLIST.md](CHECKLIST.md) (item-by-item), [PROJECT_PLAN.md](PROJECT_PLAN.md) (tiers), [ADA_SETUP.md](ADA_SETUP.md) (cluster) and [reports/DATA_CARD.md](reports/DATA_CARD.md) (cohort).

Proposal: Claude Doc *Final Proposal: When Can Surgery Be Safely Avoided?*, https://claude.ai/code/artifact/865ff753-5568-4a1a-b51e-65163dfe6a21

## Where we are

| Tier | State |
|---|---|
| 0 Pre-flight | **DONE, GO** (commit `e164061`). Only A6 is open (course dates, report format). MNJ data is not expected and not depended on |
| 1 Data + baselines | **DONE, gate passed** (commit `8921d1e`). 865/865 processed; B1 test 0.717, B2 test 0.784. [reports/tier1_gate.md](reports/tier1_gate.md) |
| 2 Rule-out + segmentation shift | **DONE, gate passed** (commit `bebd74e`). ANCHOR-tab test AUROC 0.843; FNR 0.070 at α = 10%; 36.7% of pCR cleared. [reports/tier2_gate.md](reports/tier2_gate.md) |
| 3 ANCHOR deep | **DONE, frozen** (tag `tier3-freeze`). ANCHOR fused cal AUROC 0.786 (p = 0.040 vs B2), 33% of pCR cleared at α = 10% (≈ tab-core 34%); "good" criterion not met. [reports/tier3_gate.md](reports/tier3_gate.md) |
| 4 External (I-SPY 1) | **DONE.** One-shot unlock 14 Oct: ANCHOR AUROC 0.847, FNR 0.098 (0.043–0.183) at α = 10%, 60% of pCR cleared (n = 112). Subgroups, decision curves, failure gallery, T2.3 done. [reports/tier4_external.md](reports/tier4_external.md), [reports/tier4_final.md](reports/tier4_final.md) |
| 5 Extensions X1–X15 | Planned (PROJECT_PLAN.md) |

Git: `e164061` (Tier 0), `60b7f88` (extensions plan + feature v2), `738df96` (GCS downloads). Plan: commit after each tier.

New scripts: `scripts/ada_radiomics.sbatch` (CPU), `scripts/ada_deep.sbatch --model M` (1 GPU; fp16 memory-mapped input cache on node `/scratch`). Laptop analysis venv: `<scratchpad>/venv` (system site-packages + openpyxl).

## Update 16 Oct 2026 (Ekansh)

**Setup.** Data restored on Ekansh's Ada account from the OneDrive backup (sha256 verified against `MANIFEST.txt`) with `scripts/restore_backup.sh`; env `~/envs/anchor` rebuilt; unit tests pass; Tier 1 / Tier 3 scripts reproduce the committed predictions exactly (B3 radiomics within 9e-4). Ada job scripts now write logs to `logs/` relative to the submit directory: **submit from `~/anchor`**.

**New analyses (CPU, laptop; each has a `reports/*_summary.md`):**

| Item | Result |
|---|---|
| **A1** local recertification ([a1_summary.md](reports/a1_summary.md)) | Local-only CRC restores the α = 10% guarantee of the BPE-broken models with ≈ 20–30 labelled local patients (FNR 0.22 → 0.085, 32–40% of pCR cleared); pooling with I-SPY 2 does not; label-free weighted CRC is safe but clears 13–23% |
| **A4** false-omission rate ([a4_summary.md](reports/a4_summary.md)) | Conformal selection controls the share of cleared patients with residual disease within a cohort, but NPV ≥ 0.85–0.90 only for 4–9% of pCR patients; FOR control breaks under shift |
| **A5** biopsy pathway ([a5_summary.md](reports/a5_summary.md)) | ANCHOR triage + core biopsy (50%): pathway miss rate 2–4% with 13–21 biopsies / 100 sparing 10–15 surgeries / 100 (biopsy alone: 50%) |
| **A6** transportability screen ([a6_summary.md](reports/a6_summary.md)) | Label-free marginal screen keeps the guarantee but misses the BPE means; bed enhancement fraction + BPE together broke it |
| **C1** registration-QC deferral ([c1_summary.md](reports/c1_summary.md)) | Defer if warped-VOI Dice < 0.1: I-SPY 1 FNR 0.098 → 0.073 (removes 2 of 8 misses), costs one pCR patient |
| **C5** RCB / RFS on I-SPY 1 ([c5_summary.md](reports/c5_summary.md)) | 6 of 8 wrongly cleared patients are RCB II–III and 4 relapsed: misses are not benign; cleared ≠ good prognosis |
| **A3** per-subtype guarantees ([a3_summary.md](reports/a3_summary.md)) | Mondrian with OOF-augmented calibration controls FNR in every subtype inside I-SPY 2 but clears only 14% of pCR (vs 43%); does not transfer (HR+/HER2− breaks on I-SPY 1) |
| **C3** vendor audit ([c3_summary.md](reports/c3_summary.md)) | Pooled threshold protects GE (FNR 0.06) but not Siemens / Philips (0.14–0.15) inside I-SPY 2; per-vendor thresholds even this out but transfer worse |
| **A2** (tabular / fusion layer) decision-focused training ([a2_summary.md](reports/a2_summary.md)) | Tail-focused pairwise loss does not raise the certified yield (pure: 34% → 15–22%; light blend: +3–6 points on cal, not replicated on test / I-SPY 1). GPU version deprioritised |
| **E2** NACT-Pilot external test ([e2_summary.md](reports/e2_summary.md)) | Pre-registered one-shot test on 46 labelled patients (41 residual, 5 pCR): the guarantee held for every model; ANCHOR (fused) and ANCHOR-tab-core both missed 0 / 41 (95% CI 0–0.086). Too few pCR (5) for yield |
| **B1–B4** four-visit study ([b_summary.md](reports/b_summary.md)) | 865 / 865 processed. Segmenter false-tumour rate in pCR 100 → 96 → 93 → 90% (Dice 0.64 → 0.008); four trajectory phenotypes (9–46% pCR); joint staged rule certifies 18% of pCR patients at 12 weeks at the same total FNR; T1 / T2 trajectory features raise T3 certified yield 34 → 36% (cal) / 38 → 42% (test) |
| **C2** bed-margin sensitivity ([c2_summary.md](reports/c2_summary.md)) | Margins 0–10 mm give cal AUROC 0.756–0.775 and 31–38% of pCR cleared at the same FNR; guarantee holds on I-SPY 1 at every margin: the 5 mm choice is not a tuning artefact |
| **E3** internal–external validation ([e3_c3b_summary.md](reports/e3_c3b_summary.md)) | Guarantee transfers across trial-site collections (FNR 0.063–0.082) and to held-out GE (0.049) but not to held-out Siemens / Philips (0.15–0.17) |
| **C3b** label-free harmonisation (same file) | Repairs the BPE breakage on I-SPY 1 without labels (ANCHOR-tab 0.22 → 0.06) but hurts NACT (case-mix shift); not a safe default |
| **C6** deferral signals ([c6_d3_summary.md](reports/c6_d3_summary.md)) | Seed disagreement helps inside I-SPY 2, registration failure on I-SPY 1; no universal signal |
| **D3** ADC / diffusion ([c6_d3_summary.md](reports/c6_d3_summary.md)) | 231 ACRIN-6698 patients: no overall gain; TN AUROC 0.74 → 0.78, TN yield 31 → 34% |
| **C7** learning curve ([c7_summary.md](reports/c7_summary.md)) | Internal guarantee / yield already fine at 50 training patients; external FNR improves 0.19 → 0.12 and stabilises with more training data |
| **A7** subtype-aware models ([a7_summary.md](reports/a7_summary.md)) | Interactions / separate models do not fix TN / HER2+ protection (trade misses between subtypes, worse transfer) |
| **A8** three-way decision ([a8_summary.md](reports/a8_summary.md)) | Joint high-probability guarantee (LTT) valid; deferral adds little; high-probability rule transfers well (I-SPY 1 FNR 0.073) |
| **E1** QIN-Breast ([e1_qin_feasibility.md](reports/e1_qin_feasibility.md)) | Deferred: no receptor status, last scan not always pre-surgery, no DCE masks |
| Data card v1.1 + CONSORT figure ([DATA_CARD.md](reports/DATA_CARD.md)) | 815 patients have all four visits (T1 850, T2 826) |

**Laptop work (16 Oct evening).** NACT-Pilot (E2) was processed on the laptop CPU (`--cohort nact --no-nnunet`, 64 / 64, 0 errors) into `data/derived_nact/` (features, radiomics, 64 crops ≈ 530 MB; not in git). Lessons: the laptop's `/tmp` is RAM (tmpfs); the frozen pipeline left ≈ 85 MB of ANTs transforms per patient there, which caused out-of-memory kills (fixed: transforms are now deleted after each patient; laptop runs use `TMPDIR=~/anchor_work/tmp` and a `systemd-run` memory cap). Big laptop ↔ Ada transfers only on the IIIT LAN (VPN measured 0.10–0.17 MB/s).

**Four-visit pipeline (B1–B3 data): finished 17 Oct, 865 / 865, 0 errors.**

**Running (17 Oct 18:20 IST): B5 four-visit deep model** `anchor.models.deep_long` (64³ crops, shared ResNet-18 per visit; `anchor_seq` = T0–T3 with T1 / T2 deltas, `anchor_t0t3_64` = T0 + T3 control on the same crops). Ada jobs 25353 / 25354, ≈ 16 h each (40 epochs, 5 folds + 5 seeds); weights saved to `~/anchor/models`. `anchor.longitudinal` (new) on all 865 patients, 4 GPU shards (`sbatch --array=0-3 scripts/ada_long.sbatch`, job 24250, started 16 Oct 20:40). Rate after 1 h: 35 / 865 done, 0 errors, 5–7 min per patient per shard → **ETA Sat 17 Oct ≈ 22:00 IST**. Pilot on 3 patients: non-registration T0/T3 features identical to the frozen pipeline (46 / 46 keys), direct bed within 1%, 3.5–6 min per patient, 5.3 GB peak RAM; Outputs: `data/derived/long/{features,crops,qc,logs}` (64³ × 1.5 mm crops, ≈ 5 MB / patient). Check:

```bash
ssh ada2 'squeue -u $USER; ls ~/anchor/data/derived/long/features | wc -l; ls ~/anchor/data/derived/long/logs'
```

Resubmitting is safe (finished patients are skipped).

**Report:** draft v0.1 in [report/ANCHOR_report_draft.md](report/ANCHOR_report_draft.md) (every number cites a file in `reports/`; section 6 waits for the four-visit run).

**Done 17 Oct:** NACT crops uploaded on LAN; Siamese / B5 scored with the frozen weights (`scripts/score_external_deep.py`, I-SPY 1 re-score reproduces to 3e-8); fused ANCHOR on NACT added to E2.

**Next:** B1 trajectory atlas / phenotypes, B2 shrinkage-pattern analysis, B3 segmentation-shift curve, B4 staged T2 / T3 certification once the run lands; then (low priority) the GPU version of A2, E1 / E2, C2 / C4, report.

## What is running and how to check

```bash
ssh -o BatchMode=yes ada 'squeue -u $USER -h -o "%i %j %T %M %N"'
ssh -o BatchMode=yes ada 'grep -l "feat_version\": 2" ~/anchor/data/derived/features/*.json | wc -l'
ssh -o BatchMode=yes ada 'ls ~/anchor/data/derived/logs'
```

The first command shows the jobs. The second counts patients done, out of 865. The third lists failed patients (`*.err`).

**If a shard died** (OOM, timeout or node failure), resubmit it; finished patients are skipped:

```bash
ssh -o BatchMode=yes ada 'cd ~/anchor && sbatch -c 5 --mem-per-cpu=3G scripts/ada_pipeline.sbatch --shard K --nshards 4'
```

**When all 4 shards finish:**

1. **Retry failures.** Delete their `.err` files, then rerun with `--pids p1,p2,...`. Known: 209967 (I/O error, transient), 213672 (missing PE2 at T0, now handled).
2. **Radiomics on Ada.** CPU job on `u22`, no GPU:
   ```bash
   python -m anchor.features.radiomics_lite
   ```
   It writes `data/derived/radiomics.csv`. Run it from `~/anchor` with `PYTHONPATH=src` and `~/envs/anchor` activated.
3. **Copy to the laptop** (small): `features/`, `radiomics.csv`:
   ```bash
   ssh -o BatchMode=yes ada 'cd ~/anchor/data/derived && tar czf - features radiomics.csv' | tar xzf - -C data/derived/
   ```
4. **Tier 1 baselines (laptop):**
   ```bash
   <venv-with-sklearn>/python scripts/baselines_tier1.py data/derived
   ```
   It writes `preds/B*.csv`, `preds/ANCHOR_tab_bed.csv` and `reports/tier1_baselines.md`. The laptop venv used so far is `/tmp/.../scratchpad/idcenv` (pandas, sklearn, scipy, openpyxl, idc-index). Recreate it if `/tmp` was cleared.
5. **Also report "B2-published"** (`scripts/baselines_prelim.py`, published Li 2020 features, 384 patients) as the reference bar, since our BPE cannot replicate the published BPE.
6. **Tier 1 gate.** Run the locked test evaluation once:
   ```bash
   python scripts/evaluate_test.py preds/B1_ftv_T3.csv --gate tier1 --reason "Tier 1 gate"
   ```
   Then update CHECKLIST, commit "Tier 1".
7. **Tier 2:**
   ```bash
   python scripts/tier2_rule_out.py preds/B*.csv preds/ANCHOR_tab_bed.csv
   ```
   Then the N3 table (already in `tier1_baselines.md`), the gate via `evaluate_test.py --gate tier2`, and commit.
8. **Tier 3:** GPU jobs:
   ```bash
   python -m anchor.models.deep --model b5_t3 | anchor | anchor_nobed | anchor_t3only
   ```
   These run on `~/anchor/data/derived/crops`; 4 GPUs in parallel, one model each. **Test one first with `--epochs 2 --seeds 1`.**

## Dry run on 788 patients (13 Oct, train / cal only)

| Model | CV AUROC | Cal AUROC |
|---|---|---|
| B0 clinical | 0.700 | 0.717 |
| B1 FTV T3 + change | 0.674 | 0.696 |
| B2 multi-feature + subtype | 0.724 | 0.754 |
| B4 nnU-Net volumes | 0.693 | 0.733 |
| ANCHOR-tab (B2 + bed features) | **0.769** | **0.787** |

Bed residual FTV alone 0.730 (vs T3 FTV 0.682). nnU-Net non-empty at T3 in 90% of pCR (n = 214). Rule-out at α = 10% (cal half-splits): % of pCR cleared B0 32.5, B2 34.6, ANCHOR-tab 38.1; Mondrian FNR slightly above α (0.11).
Note: the 52% on the 12 Oct slides came from the published-feature subset (92 cal patients) and was optimistic.

## Key results so far (train / cal only; test untouched)

| Result | Value |
|---|---|
| Eligible cohort | 865 (T0 + T3 masks, pCR). Split 517 / 173 / 175 |
| FTV pipeline | Reproduces published UCSF FTV **exactly** (Spearman 1.000) |
| Expert-mask alignment | Index-space flip rule; expert vs UCSF FTV Dice ≈ 0.6 |
| nnU-Net at T0 vs expert | Dice median 0.88–0.91 (out-of-fold models) |
| **Segmentation shift (N3), interim n = 187** | At T3 nnU-Net is **non-empty in 93% of pCR patients**; T3 Dice vs UCSF FTV ≈ 0.006 |
| Registration (SyNRA, early phase) | Warped-VOI Dice 0.71; residual T3 FTV inside bed 53% vs 29% without registration |
| Preliminary B2 (published features, n = 217 / 92) | Train-CV 0.75, cal 0.82 (matches published 0.81) |
| Interim (v1 features, n = 138 / 49) | B0 clinical ≈ 0.69; ANCHOR-tab-bed ≈ 0.68; bed residual-FTV single feature ≈ 0.70 (strongest) |
| Conformal (prelim B2b, cal halves) | α = 10% → mean FNR 0.096, yield 23% of all / 52% of pCR |

## Decisions made (don't revisit without reason)

- **Positive class** = residual disease (non-pCR); pCR = ypT0/is ypN0 (I-SPY).
- **Eligibility:** VOLSER analysis masks at T0 and T3. Uni-lateral crop preferred, bi-lateral accepted.
- **FTV** = analysis-mask value 0. VOI = bit 32 clear.
- **Feature v2:**
  - PE and SER recomputed from DCE phases (first post-contrast vs pre; last phase for SER), because UCSF PE2 scaling is inconsistent.
  - Longest diameter on the largest connected FTV component.
  - BPE = enhancement of non-background tissue more than 10 mm outside the VOI. It does **not** replicate the published BPE.
- **Tumour bed** = expert T0 mask warped by ANTs SyNRA (early phase, Mattes) and dilated 5 mm. Falls back to the T3 VOI centre for the crop if the bed misses the T3 VOI.
- **Crops:** 96³ at 1 mm in T3 space. T0 is warped. Contents: pre / early / late phases + masks.
- **Test split** is touched only through `scripts/evaluate_test.py` at gates (logged in `reports/test_access_log.csv`).
- **The laptop is not used for bulk data** (< 0.7 MB/s from IDC; 15 GB free). Only small files and HF weights go through it.

## Open issues / risks

| Issue | Note |
|---|---|
| H3 risk | Imaging may not beat clinical variables + volume (as in LIMA); N1 / N3 stand regardless |
| Mondrian strata | HER2+ strata are too small in cal (15 / 27): pooled threshold used |
| C5 | pCR wording to confirm in the TCIA data dictionary |
| D2 | Han et al. tumour-preserving registration not tried (extension X3) |
| A6 | Course dates, report format, talk date: still unknown. MNJ data not expected (not depended on) |
