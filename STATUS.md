# STATUS / handoff (last updated Mon 12 Oct 2026, 09:30 IST)

Read this first when resuming. Details are in [CHECKLIST.md](CHECKLIST.md) (item-by-item), [PROJECT_PLAN.md](PROJECT_PLAN.md) (tiers), [ADA_SETUP.md](ADA_SETUP.md) (cluster) and [reports/DATA_CARD.md](reports/DATA_CARD.md) (cohort).

Proposal: Claude Doc *Final Proposal: When Can Surgery Be Safely Avoided?*, https://claude.ai/code/artifact/865ff753-5568-4a1a-b51e-65163dfe6a21

## Where we are

| Tier | State |
|---|---|
| 0 Pre-flight | **DONE, GO** (commit `e164061`). Only A6 is open (course dates; message MNJ; ask MNJ about the broken DOI). Owner: Rohan |
| 1 Data + baselines | **IN PROGRESS.** Full pipeline (feature v2) running on Ada: jobs **17501–17504**, started 09:13 Mon. ETA ≈ 00:00–01:00 Tue, then radiomics + baselines (≈ 1–2 h) |
| 2 Rule-out + segmentation shift | Code ready (`scripts/tier2_rule_out.py`, N3 table in `scripts/baselines_tier1.py`) |
| 3 ANCHOR deep | Code ready (`src/anchor/models/deep.py`), not yet run on GPU |
| 4 External (I-SPY 1) | Not started. Labels locked in `~/anchor/data/locked/` on Ada |
| 5 Extensions X1–X15 | Planned (PROJECT_PLAN.md) |

Git: `e164061` (Tier 0), `60b7f88` (extensions plan + feature v2). Plan: commit after each tier.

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
