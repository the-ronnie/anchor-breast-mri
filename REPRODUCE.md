# Reproducing ANCHOR

Three levels, from minutes to days. All imaging data are public (TCIA / IDC, MAMA-MIA); the derived data and weights are in a private backup available from the authors on request.

| Level | What it reproduces | Needs | Time |
|---|---|---|---|
| A | Every table and figure in `reports/` from the frozen predictions | This repo + `data_small.tar` + `data_laptop_extra.tar` | ~10 min, laptop CPU |
| B | The deep-model scores from the frozen weights; occlusion maps; the demo | + crop archives + `models_frozen.tar` | ~1 h, one GPU |
| C | Everything from the raw public scans | GPU cluster, MAMA-MIA (Synapse account) | ~2–3 days of compute |

## Level A: analyses (laptop)
```bash
pip install -r requirements.txt          # Python 3.12+ (tested 3.12, 3.14)
python -m pytest tests/                  # conformal / metrics unit tests
tar xf data_small.tar && tar xf data_laptop_extra.tar   # at the repo root: creates data/
bash scripts/reproduce_analyses.sh       # re-runs 37 analysis scripts, then lists changed reports
```
Expected: all scripts run and no report table changes except `reports/test_access_log.csv` (new lines) and the benign differences listed in [reports/audit_2026-10-19.md](reports/audit_2026-10-19.md). Each report says which script wrote it; [reports/INDEX.md](reports/INDEX.md) maps questions to reports. The frozen predictions in `preds/` (train out-of-fold, cal, test, external) are in git.

**One-time looks are not re-run** by the script: `evaluate_test.py`, `evaluate_external.py`, `evaluate_nact.py`, `v2_evaluate.py --unlock` and `b5_evaluate.py` touch held-out labels and refuse to run without a logged `--reason`. Their outputs are committed; re-running them adds a line to the test-access log.

## Level B: deep models from saved weights (one GPU)
```bash
pip install -r requirements-imaging.txt  # Python 3.12; torch from the cu126 index on GPU
tar xf crops_ispy2.tar && tar xf longcrops_ispy2.tar && tar xf crops_ispy1.tar && tar xf crops_nact.tar
tar xf models_frozen.tar                 # models/anchor_seed0-4.pt (+ models_experiments.tar for the variants)
python scripts/score_external_deep.py --crops data/derived_ispy1/crops --tag ispy1 --models anchor --check
                                         # re-scores I-SPY 1 with the saved weights; compares with preds/ (matched to ~3e-8)
python scripts/x5b_occlusion.py models data/derived/crops 157270   # occlusion map for one patient (X5b)
python app/anchor_demo.py                      # demo app (local)
```
On a Slurm cluster the same steps are wrapped in `scripts/ada/*.sbatch` (see [ADA_SETUP.md](ADA_SETUP.md)).

## Level C: from the raw public data
1. **Environment:** `requirements-imaging.txt` (exact versions used: `env/ada_gpu_freeze_2026-10-20.txt`; Slurm build script `scripts/ada/ada_env_build.sbatch`).
2. **Inputs not in git** (sources in [reports/DATA_CARD.md](reports/DATA_CARD.md)):
   - TCIA clinical sheets into `data/clinical/` and `data/locked/` (I-SPY 2 `ISPY2-Imaging-Cohort-1-Clinical-Data.xlsx`, `Multi-feature-MRI-NACT-Data.xlsx`; I-SPY 1 `I-SPY-1-All-Patient-Clinical-and-Outcome-Data.xlsx`, `SharedClinicalAndRFS.xls`; NACT-Pilot clinical sheet).
   - MAMA-MIA expert masks and nnU-Net weights from Synapse (`syn60868042`, CC BY-NC 4.0; needs a Synapse account): `scripts/ada/mamamia_download.sh`.
   - Scans are downloaded per patient from the NCI Imaging Data Commons by the pipeline (`idc-index` 0.13.1); nothing to fetch by hand.
3. **Frozen split:** `splits/ispy2_split_v1.csv` (in git; `scripts/make_split.py` documents how it was made; do not regenerate).
4. **Per-patient pipeline** (registration, tumour bed, features, crops): `sbatch --array=0-3 scripts/ada/ada_pipeline.sbatch` for I-SPY 2, then with `--cohort ispy1` and `--cohort nact`. About 1 min per patient per GPU node.
5. **Four-visit pipeline:** `sbatch --array=0-3 scripts/ada/ada_long.sbatch` (and per cohort).
6. **Radiomics:** `sbatch scripts/ada/ada_radiomics.sbatch`.
7. **Feature tables and tabular baselines:** `python scripts/baselines_tier1.py`.
8. **Deep models:** `sbatch scripts/ada/ada_deep.sbatch --model anchor` (5 seeds; variants via `--model`).
9. **Fusion and freeze:** `python scripts/tier3_analysis.py`; then the gates (`evaluate_test.py`, `evaluate_external.py`, `evaluate_nact.py`) and Level A.

**Expected differences at Level C.** GPU training is not bit-identical across hardware and library versions, so re-trained CNN scores differ slightly from `preds/`; the tabular models, conformal thresholds and all CPU analyses are deterministic. IDC data releases can change; the run used `idc-index` 0.13.1. Registration (ANTs SyN) is seeded but multi-threaded, so features can differ in the last decimals.
