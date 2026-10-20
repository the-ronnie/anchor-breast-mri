# ANCHOR: certified MRI rule-out of residual breast cancer after neoadjuvant chemotherapy

Course project, *Topics in AI for Healthcare* (IIIT Hyderabad), with MNJ Institute of Oncology as clinical partner. Proposal: [docs/Final_Proposal_When_Can_Surgery_Be_Safely_Avoided.pdf](docs/Final_Proposal_When_Can_Surgery_Be_Safely_Avoided.pdf).

**Question.** After neoadjuvant chemotherapy (NAC), 18% of breast-cancer patients overall (30–50% in triple-negative and HER2+ disease) have no residual cancer (pCR), yet all have surgery. Can MRI identify patients who could be triaged to a biopsy work-up instead, **with a guaranteed cap on the share of residual cancers that are missed**?

**Approach.** Register the pre-treatment (T0) MRI onto the pre-surgery (T3) MRI, carry the expert tumour mask (or the automatic nnU-Net mask, equally good: [H1](reports/h1_summary.md)) forward as a *tumour-bed prior*, measure what remains in the bed (volume, kinetics, radiomics) plus a Siamese 3D CNN on T0/T3 crops, fuse with subtype, and set the decision threshold with **conformal risk control** so that the miss rate (FNR) is ≤ α on new patients.

## Headline results

| | I-SPY 2 test (n = 175) | I-SPY 1 external (n = 112) |
|---|---|---|
| ANCHOR (fused) AUROC | 0.846 | 0.847 |
| Miss rate at α = 10% (95% CI) | 0.052 (0.019–0.110) | **0.098 (0.043–0.183)**: guarantee held |
| pCR patients cleared | 32% | 60% |
| NPV of the cleared group | 0.76 | 0.69 |

- Second external test, Breast-MRI-NACT-Pilot (46 labelled, 41 residual): the guarantee held for every tabular model; ANCHOR-tab-core missed 0 / 41 (95% CI 0–8.6%) ([E2](reports/e2_summary.md)).
- Pre-treatment segmenters fail after chemotherapy: MAMA-MIA nnU-Net marks "tumour" in 91% of pCR patients at T3.
- Models using site-specific features (BPE proxy, bed enhancement fraction) broke the guarantee externally (FNR 0.22–0.23).
- With biopsy: ANCHOR triage + a 50%-sensitive core biopsy misses 2–4% of residual cancers, with 13–21 biopsies per 100 patients sparing 10–15 surgeries ([A5](reports/a5_summary.md)).
- Deployment tools: ~30 labelled local patients re-certify a broken threshold, an anytime-valid monitor flags a broken guarantee within ~70 patients, and the guarantee transfers across trial-site collections but is weaker on held-out Siemens / Philips scanners ([A1](reports/a1_summary.md), [E3](reports/e3_c3b_summary.md)).
- Four-visit study (T0–T3, 865 patients): the segmenter's false "tumour" rate in pCR stays ≥ 90% through treatment; a staged rule certifies 18% of pCR patients at 12 weeks; trajectory features raise the certified yield ([B1–B4](reports/b_summary.md)).
- **ANCHOR v2** (pre-registered; frozen inputs + T1 / T2 trajectory features): the guarantee held on the I-SPY 2 test split (FNR 0.061), on I-SPY 1 (0.134, CI includes 0.10) and on NACT-Pilot (1/41). Its +10-point yield gain on the test split was split luck: over 200 re-splits the trajectory features add +0.6 points ([v2](reports/v2_summary.md), [E9](reports/e9_summary.md), [G7](reports/g7_summary.md)). A CNN on all four visits adds nothing ([B5](reports/b5_summary.md)).
- **Against current practice** (I-SPY 1): at the same yield ANCHOR misses as many residual cancers as a radiologic complete response; requiring both to agree misses 2/82 with NPV 0.82 ([R1](reports/r1_summary.md)).
- **Robustness:** synthetic scanner / protocol shifts do not break the guarantee ([X8](reports/x8_summary.md)); a shift in subtype mix can, and label-free mix weighting fixes it ([S2](reports/s2_summary.md)).
- The rule is a **triage to biopsy**, not an omission rule: the misses are mostly RCB II–III and half relapse ([C5](reports/c5_summary.md)).

Full story: [STATUS.md](STATUS.md) (start here), tier gates in `reports/tier*_gate.md`, extension results in `reports/*_summary.md`.

## Repository

| Path | Contents |
|---|---|
| `src/anchor/pipeline.py` | Frozen per-patient T0 + T3 pipeline: VOLSER decode, features, ANTs SyN registration, tumour bed, nnU-Net, 96³ crops |
| `src/anchor/longitudinal.py` | Four-visit (T0 → T1 → T2 → T3) pipeline: per-visit features, chained registration, beds, change / shrinkage-pattern features, 64³ crops |
| `src/anchor/models/deep.py` | 3D ResNet-18 baselines and the Siamese T0/T3 model |
| `src/anchor/models/deep_long.py` | B5 four-visit Siamese model and its T0 + T3 control (64³ crops) |
| `app/` | Demo app and its 9 case files |
| `src/anchor/conformal/crc.py` | Conformal risk control, Neyman–Pearson and Mondrian thresholds (unit-tested) |
| `src/anchor/eval/`, `src/anchor/io/` | Metrics (bootstrap, DeLong, Clopper–Pearson), prediction-file format, DICOM / SEG readers, I-SPY 1 loader |
| `scripts/ada/` | Ada job scripts (`ada_*.sbatch`), backup restore / archive, MAMA-MIA download |
| `scripts/` | Tier scripts (`baselines_tier1.py`, `tier2_rule_out.py`, `tier3_analysis.py`, `evaluate_test.py`, `evaluate_external.py`, `tier4_reports.py`), extension analyses (`a*_*`, `b_longitudinal.py`, `c*_*`, `d3_*`, `e3_*`), ANCHOR v2 (`v2_evaluate.py`, `v2_posthoc.py`, `b5_evaluate.py`), round 3–4 (`r1_*`, `s2_*`, `f1_*`, `p4_*`, `x5_*`, `x6_*`, `x8_*`, `g7_*`, `e9_*`, `n10_*`), demo export (`demo_cam.py`, `demo_build.py`), external scoring with saved weights (`score_external_deep.py`, `score_external_long.py`) |
| `splits/ispy2_split_v1.csv` | Frozen split: 517 train / 173 cal / 175 test, stratified by subtype × pCR |
| `preds/` | Frozen per-patient prediction files for every model (train out-of-fold, cal, test; I-SPY 1 scores) |
| `reports/` | Every experiment's summary + detail file; start at [reports/INDEX.md](reports/INDEX.md). Superseded files in `reports/archive/` |
| `report/` | Course report draft and its figures |
| `docs/` | Proposal, project plan, experiment checklist, future-work review; `docs/history/` has the 12–16 Oct handoff notes |
| `data/` (not in git) | Derived features, crops, clinical sheets; restored from the project backup (see below) |

## Reproducing

**Step-by-step guide for a third party: [REPRODUCE.md](REPRODUCE.md)** (level A: all analyses from frozen predictions in ~10 min; B: deep scores from saved weights; C: from raw public scans). Python dependencies: `requirements.txt` (analysis), `requirements-imaging.txt` (imaging / GPU); exact environments in `env/`.

**Laptop (analysis only).** Everything under `scripts/a*_*.py`, `scripts/c*_*.py` runs in seconds with plain Python 3 (numpy, scipy, pandas, scikit-learn, matplotlib, openpyxl) from `preds/` plus two small feature tables in `data/derived*/features_table.csv`.

**Ada cluster (imaging).** See [ADA_SETUP.md](ADA_SETUP.md). In short:

```bash
# code: copy the repo to ~/anchor; data: put the backup archives in /share1/$USER/anchor_backup, then
bash scripts/ada/restore_backup.sh                 # verifies sha256 against MANIFEST.txt, unpacks data/ and models/
sbatch scripts/ada/ada_env_build.sbatch            # builds ~/envs/anchor (submit every job from ~/anchor)
python -m anchor.pipeline --shard K --nshards N        # frozen T0+T3 pipeline (already done for all patients)
sbatch --array=0-3 scripts/ada/ada_long.sbatch             # four-visit pipeline
```

Unit tests: `python -m pytest tests/`.

**Demo app.** `~/anchor_work/nactenv/bin/python app/anchor_demo.py` (needs `gradio`) opens a local page. Load a case file (`app/demo_cases/*.anchor.npz`: 9 real I-SPY 2 / I-SPY 1 / NACT-Pilot patients covering cleared pCR, flagged residual disease, an honest miss and a registration-failure deferral) and press Run. The pipeline is replayed step by step: input scans, contrast kinetics, baseline tumour, registration, tumour bed, segmenter check, features, models + occlusion map (where the CNN's score depends on the image), and the certified decision with a live α slider. The stage images are the saved outputs of the real pipeline (`--demo-stages`, rebuilt with `scripts/ada/ada_demo_export.sbatch` + `scripts/demo_build.py`); the decision is computed live.

**Laptop imaging runs (small cohorts, e.g. NACT-Pilot).** The frozen pipeline also runs on a laptop CPU without nnU-Net (`python -m anchor.pipeline --cohort nact --no-nnunet`, ≈ 45 s / patient, ≈ 3–4 GB RAM). ANTsPy needs Python ≤ 3.12 (`uv venv -p 3.12`). Keep envs, downloads and `TMPDIR` on disk (not in a RAM-backed `/tmp`), run one heavy process at a time inside a memory cap (`systemd-run --user --property=MemoryMax=5G ...`), and quote paths that contain spaces.

## Data

Public data only: I-SPY 2 / ACRIN-6698 and I-SPY 1 from the NCI Imaging Data Commons (TCIA collections), clinical sheets from TCIA, expert T0 masks and nnU-Net weights from MAMA-MIA (Synapse). Cohort flow and definitions: [reports/DATA_CARD.md](reports/DATA_CARD.md). No MNJ patient data is used; the project does not depend on it.

## Where things live
| What | Where |
|---|---|
| Code, docs, reports, figures, splits, prediction CSVs, demo case files | This GitHub repo |
| Derived features, QC images, frozen ANCHOR weights, MAMA-MIA copy, env | Ada `~/anchor` (project account) |
| Image crops and experiment checkpoints | Ada `/share1/$USER/anchor_backup_2026-10-20/` (tar + sha256 manifest; restore in [ADA_SETUP.md](ADA_SETUP.md) §3) |
| Full 14–15 Oct backup | OneDrive `ANCHOR_backup_2026-10-14/` and Ada `/share1/$USER/anchor_backup/` |
| Raw MRI | Not stored: re-downloaded from IDC / TCIA by the pipeline (`idc-index`) |
