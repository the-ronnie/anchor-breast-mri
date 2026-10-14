# STATUS / handoff (last updated Wed 14 Oct 2026, 17:45 IST)

Read this first when resuming. Details are in [CHECKLIST.md](CHECKLIST.md) (item-by-item), [PROJECT_PLAN.md](PROJECT_PLAN.md) (tiers), [ADA_SETUP.md](ADA_SETUP.md) (cluster) and [reports/DATA_CARD.md](reports/DATA_CARD.md) (cohort).

Proposal: Claude Doc *Final Proposal: When Can Surgery Be Safely Avoided?*, https://claude.ai/code/artifact/865ff753-5568-4a1a-b51e-65163dfe6a21

## Where we are

| Tier | State |
|---|---|
| 0 Pre-flight | **DONE, GO** (commit `e164061`). Only A6 is open (course dates; message MNJ; ask MNJ about the broken DOI). Owner: Rohan |
| 1 Data + baselines | **DONE, gate passed** (commit `8921d1e`). 865/865 processed; B1 test 0.717, B2 test 0.784. [reports/tier1_gate.md](reports/tier1_gate.md) |
| 2 Rule-out + segmentation shift | **DONE, gate passed** (commit `bebd74e`). ANCHOR-tab test AUROC 0.843; FNR 0.070 at α = 10%; 36.7% of pCR cleared. [reports/tier2_gate.md](reports/tier2_gate.md) |
| 3 ANCHOR deep | **DONE, frozen** (tag `tier3-freeze`). ANCHOR fused cal AUROC 0.786 (p = 0.040 vs B2), 33% of pCR cleared at α = 10% (≈ tab-core 34%); "good" criterion not met. [reports/tier3_gate.md](reports/tier3_gate.md) |
| 4 External (I-SPY 1) | **DONE.** One-shot unlock 14 Oct: ANCHOR AUROC 0.847, FNR 0.098 (0.043–0.183) at α = 10%, 60% of pCR cleared (n = 112). Subgroups, decision curves, failure gallery, T2.3 done. [reports/tier4_external.md](reports/tier4_external.md), [reports/tier4_final.md](reports/tier4_final.md) |
| 5 Extensions X1–X15 | Planned (PROJECT_PLAN.md) |

Git: `e164061` (Tier 0), `60b7f88` (extensions plan + feature v2), `738df96` (GCS downloads). Plan: commit after each tier.

New scripts: `scripts/ada_radiomics.sbatch` (CPU), `scripts/ada_deep.sbatch --model M` (1 GPU; fp16 memory-mapped input cache on node `/scratch`). Laptop analysis venv: `<scratchpad>/venv` (system site-packages + openpyxl).

## ⏸ STOPPED — waiting for Rohan's review (14 Oct 17:45)

Tiers 0–4 are complete and committed (tag `tier3-freeze`; Tier 4 commit `49df3ff`). The future-work review is [FUTURE_WORK_REVIEW.md](FUTURE_WORK_REVIEW.md). **Do not start anything new until Rohan approves items from it.** No jobs are running on Ada.

Headline numbers:
- I-SPY 2 test: ANCHOR (fused) AUROC 0.846, FNR 0.052, 32% of pCR cleared.
- **I-SPY 1 external:** AUROC 0.847, FNR 0.098 (0.043–0.183) at α = 10%, 60% of pCR cleared, NPV 0.69.
- BPE-using models broke the guarantee externally (FNR 0.22–0.23).

## STOP POINT (agreed with Rohan, 14 Oct 00:45)

Finish only: Tier 3 (T3.6 fusion, T3.7 ablations, T3.8 freeze + gate) and Tier 4 (T4.2 one-shot I-SPY 1 unlock, T4.3 subgroups, T4.4 decision curves, T4.5 failure gallery) + T2.3 at the final gate. Commit, update docs, then write a **thorough review + deep analysis of further value-adding work** (`FUTURE_WORK_REVIEW.md`: extensions beyond X1–X15, incl. a T0→T1→T2→T3 longitudinal tumour-trajectory study using the mid-treatment visits, kept separate from the other team's pre-chemo work; literature check, data/compute feasibility, expected value), then **stop and wait for Rohan's review**. Do not start Tier 5 extensions, B6, NACT-Pilot or the writing track without his go-ahead.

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
| A6 | Course dates / MNJ (Rohan) |
