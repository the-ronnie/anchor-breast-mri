# STATUS (last updated Sat 17 Oct 2026, 19:45 IST)

**Owner from 16 Oct: Ekansh** (all remaining work; Rohan did Tiers 0–4, 12–14 Oct, see [HANDOFF_NOTES.md](HANDOFF_NOTES.md)). Final formal report due **end of November 2026**; until then the focus is experiments. MNJ data is not expected and nothing depends on it.

Other docs: [README.md](README.md) (overview, how to reproduce) · [CHECKLIST.md](CHECKLIST.md) (item by item) · [FUTURE_WORK_REVIEW.md](FUTURE_WORK_REVIEW.md) (menu + status box) · [ADA_SETUP.md](ADA_SETUP.md) (cluster, section 7 = second-account lessons) · [reports/DATA_CARD.md](reports/DATA_CARD.md) · proposal PDF in `docs/`.

## ▶ Resume here (17 Oct, 19:45 IST)

**Where things live.** Code: GitHub `the-ronnie/anchor-breast-mri` (`master`, everything pushed except anything after this line). Laptop working copy: `~/Music/Topic in Ai/anchor-breast-mri` (quote the path: it has spaces). Laptop heavy-tool env: `~/anchor_work/nactenv` (Python 3.12, ANTsPy, idc-index, gradio; keep envs / downloads / `TMPDIR` out of `/tmp`, which is RAM). Ada: project account via `ssh ada2`, project at `~/anchor`, env `~/envs/anchor` (only on compute nodes), **submit jobs from `~/anchor`** (relative log paths), QoS allows **4 jobs** at a time. Big laptop ↔ Ada transfers only on the IIIT LAN (VPN ≈ 0.1 MB/s); small files (features, preds, logs) are fine over VPN.

**Running on Ada (check with `ssh ada2 'squeue -u $USER'`):**

| Job | What | ETA (IST) | Output |
|---|---|---|---|
| 25354 `anchor_dlong` | B5 control: T0 + T3 Siamese on 64³ crops (`--model anchor_t0t3_64`) | Sun 18 Oct ≈ 02:30 | `~/anchor/preds/anchor_t0t3_64{,_seeds}.csv`, weights in `~/anchor/models` |
| 25353 `anchor_dlong` | B5 four-visit model (`--model anchor_seq`) | Sun 18 Oct ≈ 06:00–06:30 | `~/anchor/preds/anchor_seq{,_seeds}.csv` |
| 25437 `long_i1` (2 shards) | four-visit pipeline on I-SPY 1 (`anchor.longitudinal --cohort ispy1`, `ANCHOR_DERIVED=~/anchor/data/derived_ispy1`); pilot on 2 patients matched the frozen features exactly | Sat 17 Oct ≈ 23:00 | `~/anchor/data/derived_ispy1/long/{features,crops,logs}` |

Progress: `grep -h "fold\|seed" ~/anchor/logs/anchor_dlong_2535*.out`, `ls ~/anchor/data/derived_ispy1/long/features | wc -l`. A died job can be resubmitted; finished patients / outputs are skipped or rewritten.

**Next steps, in order:**
1. When `long_i1` ends: pull `data/derived_ispy1/long/{features,logs}` to the laptop (small; `ssh ada2 'cd ~/anchor/data/derived_ispy1/long && tar czf - features logs' | tar xzf - -C data/derived_ispy1/long`).
2. When both B5 jobs end: copy `preds/anchor_seq*.csv`, `preds/anchor_t0t3_64*.csv` to the laptop `preds/` (force-add to git: `preds/` is gitignored).
3. `python3 scripts/v2_evaluate.py --check` → applies the **pre-registered** deep-branch rule ([reports/v2_preregistration.md](reports/v2_preregistration.md)) on train / cal only. Current check without B5: v2-tab cal AUROC 0.793 vs frozen fused 0.786; cal-halves yield 36% vs 33%.
4. `python3 scripts/v2_evaluate.py --unlock --reason "..."` → **one** logged look at the I-SPY 2 test split + I-SPY 1 transfer → write `reports/v2_summary.md`; also evaluate the B4 staged rule externally on I-SPY 1 with the new I-SPY 1 four-visit features (post hoc unless added to the pre-registration first).
5. Write the B5 result (four-visit CNN vs its T0 + T3 control, and vs the frozen Siamese) as `reports/b5_summary.md`.
6. Parked until experiments are finished: demo app (`app/anchor_demo.py`, works with NACT crops; I-SPY crops need a LAN copy), report (draft v0.1 in `report/`).

## Results so far (all committed; each row links its summary)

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
| **Segmentation shift (N3), interim n = 187** | At T3 nnU-Net is **non-empty in 93% of pCR patients**; T3 Dice vs UCSF FTV ≈ 0.006 |

Tier-level headline (Tiers 0–4, Rohan): ANCHOR (fused) I-SPY 2 test AUROC 0.846, FNR 0.052 at α = 10%, 32% of pCR cleared; I-SPY 1 external FNR 0.098 (0.043–0.183), 60% cleared; segmenter "tumour" in 91% of pCR patients at T3.

## Where we are

| Tier | State |
|---|---|
| 0 Pre-flight | **DONE, GO** (commit `e164061`). Only A6 is open (course dates, report format). MNJ data is not expected and not depended on |
| 1 Data + baselines | **DONE, gate passed** (commit `8921d1e`). 865/865 processed; B1 test 0.717, B2 test 0.784. [reports/tier1_gate.md](reports/tier1_gate.md) |
| 2 Rule-out + segmentation shift | **DONE, gate passed** (commit `bebd74e`). ANCHOR-tab test AUROC 0.843; FNR 0.070 at α = 10%; 36.7% of pCR cleared. [reports/tier2_gate.md](reports/tier2_gate.md) |
| 3 ANCHOR deep | **DONE, frozen** (tag `tier3-freeze`). ANCHOR fused cal AUROC 0.786 (p = 0.040 vs B2), 33% of pCR cleared at α = 10% (≈ tab-core 34%); "good" criterion not met. [reports/tier3_gate.md](reports/tier3_gate.md) |
| 4 External (I-SPY 1) | **DONE.** One-shot unlock 14 Oct: ANCHOR AUROC 0.847, FNR 0.098 (0.043–0.183) at α = 10%, 60% of pCR cleared (n = 112). Subgroups, decision curves, failure gallery, T2.3 done. [reports/tier4_external.md](reports/tier4_external.md), [reports/tier4_final.md](reports/tier4_final.md) |
| 5 Extensions X1–X15 | Planned (PROJECT_PLAN.md) |

## Infrastructure notes (16–17 Oct)
- Data restored on the project Ada account from the OneDrive backup (`scripts/restore_backup.sh`, sha256 verified); Tier 1 / Tier 3 scripts reproduce the committed predictions.
- Pipeline fixes: nnU-Net weights unpacked privately then renamed (shards on one node raced); ANTs transforms deleted after each patient (they filled RAM-backed `/tmp` on the laptop and caused OOM kills).
- NACT-Pilot was processed on the laptop CPU (`--cohort nact --no-nnunet`) inside `systemd-run --user --property=MemoryMax=5G`; crops were uploaded to Ada on the LAN for deep scoring (`scripts/score_external_deep.py`, I-SPY 1 re-score reproduces the committed scores to 3e-8).
- Test-split / outcome accesses are all logged in `reports/test_access_log.csv` (Tier gates ×4, I-SPY 1 unlock, NACT ×2).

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
- **Four-visit crops:** 64³ at 1.5 mm in T3 space (same 96 mm field of view), all visits warped directly to T3.
- **ANCHOR v2** is pre-registered; its features, deep-branch rule and endpoints may not change after the first test access.

## Open issues / risks

| Issue | Note |
|---|---|
| Uneven protection | TN / HER2+ and non-GE scanners get worse protection than the average (A3, A7, C3, E3); per-group guarantees cost most of the yield |
| NPV | ≈ 0.7: the rule is a triage to biopsy, not an omission rule (A4, A5, C5) |
| External evidence | Both external cohorts are from the UCSF / I-SPY network; QIN-Breast deferred (E1) |
| C5 (label) | pCR wording to confirm in the TCIA data dictionary |
| D2 | Han et al. tumour-preserving registration not tried (extension X3) |
| A6 (logistics) | Course talk date / report format still unknown (report due end of November) |
