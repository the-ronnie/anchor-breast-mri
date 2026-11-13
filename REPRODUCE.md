# Reproducing ANCHOR

Three levels, from minutes to days. All imaging data are public (TCIA / IDC, MAMA-MIA). The derived data and weights are in two **private** Hugging Face repositories (access on request, because they are derived from TCIA and MAMA-MIA data under those collections' licences):
- [datasets/Ekansh112/anchor-data](https://huggingface.co/datasets/Ekansh112/anchor-data): `data_small.tar`, `data_extra.tar`, `misc_extra.tar`, the crop archives, `models_frozen.tar`, `models_experiments.tar`, `models_h4.tar` and `MANIFEST.txt` (sha256 of each). Download with `hf download Ekansh112/anchor-data --repo-type dataset --local-dir backup` and check with `sha256sum`.
- [Ekansh112/anchor-models](https://huggingface.co/Ekansh112/anchor-models): the frozen ANCHOR weights, `frozen_params.json` (stacker, threshold) and a model card.

Without access, Level C rebuilds everything from the public scans.

| Level | What it reproduces | Needs | Time |
|---|---|---|---|
| A | Every table and figure in `reports/` from the frozen predictions | This repo + `data_small.tar` + `data_extra.tar` (+ `misc_extra.tar` for the X5 figure) | ~30 min, CPU |
| B | The deep-model scores from the frozen weights; occlusion maps; the demo | + crop archives + `models_frozen.tar` | ~1 h, one GPU |
| C | Everything from the raw public scans | GPU cluster, MAMA-MIA (Synapse account) | ~2–3 days of compute |

## Level A: analyses (CPU)
```bash
pip install -r requirements.txt          # Python 3.12+ (tested 3.12, 3.14)
python -m pytest tests/                  # conformal / metrics, QC, logging, monitor and explanation unit tests (17)
tar xf data_small.tar && tar xf data_extra.tar   # at the repo root: creates data/
bash scripts/reproduce_analyses.sh       # re-runs 46 analysis scripts (incl. the FUTURE-AI analyses y1 to y6), then lists changed reports
```
Expected: all scripts run and no report table changes except `reports/test_access_log.csv` (new lines) and benign differences. Tested 20 Oct 2026 on a fresh clone with the backup data: every report table matched except
- floating-point noise in reproduction checks (`a6_transportability.md`, ~1e-16);
- `h2_subgroups.md`: with pandas ≥ 3 the row for 3 patients with missing age is dropped;
- `tier2_rule_out.md` / `tier2_curves.csv`: the committed table is a 13 Oct snapshot with a slightly different model list (see [reports/audit_2026-10-19.md](reports/audit_2026-10-19.md));
- figures (`*.png`): re-rendered pixels with a different matplotlib, same content. Each report says which script wrote it; [reports/INDEX.md](reports/INDEX.md) maps questions to reports. The frozen predictions in `preds/` (train out-of-fold, cal, test, external) are in git.

**One-time looks are not re-run** by the script: `evaluate_test.py`, `evaluate_external.py`, `evaluate_nact.py`, `v2_evaluate.py --unlock` and `b5_evaluate.py` touch held-out labels and refuse to run without a logged `--reason`. Their outputs are committed; re-running them adds a line to the test-access log.

## Level B: deep models from saved weights (one GPU)
```bash
pip install -r requirements-imaging.txt  # Python 3.12; torch from the cu126 index on GPU
tar xf crops_ispy2.tar && tar xf longcrops_ispy2.tar && tar xf crops_ispy1.tar && tar xf crops_nact.tar
tar xf models_frozen.tar                 # models/anchor_seed0-4.pt (+ models_experiments.tar for the variants)
python scripts/score_external_deep.py --crops data/derived_ispy1/crops --tag ispy1 --models anchor --check
                                         # re-scores I-SPY 1 with the saved weights; compares with preds/ (matched to ~3e-8)
python scripts/x5b_occlusion.py models data/derived/crops 157270   # occlusion map for one patient (X5b)
python scripts/x5_deep_attention.py && python scripts/x5_deep_eval.py   # X5 attention analysis
python app/anchor_demo.py                      # demo app (local)
# FUTURE-AI faithfulness test of the CNN occlusion maps (Y4b; 60 calibration patients, about 1.5 h on 4 GPUs):
#   list in data/faith_ids.txt (30 residual + 30 pCR calibration patients, seed 2026); one job per GPU:
#   sbatch scripts/y4b_faithfulness_array.sbatch      # writes reports_y4b/y4b_s*.csv
python scripts/y4b_summarise.py reports/y4b_data/y4b    # on a laptop, after copying the CSVs: reports/y4b_occlusion_faithfulness.md
```
On a Slurm cluster the same steps are wrapped in `scripts/cluster/*.sbatch`.

## Level C: from the raw public data
1. **Environment:** `requirements-imaging.txt` (exact versions used: `env/gpu_freeze_2026-10-20.txt`; Slurm build script `scripts/cluster/env_build.sbatch`).
2. **Inputs not in git** (sources in [reports/DATA_CARD.md](reports/DATA_CARD.md)):
   - TCIA clinical sheets into `data/clinical/` and `data/locked/` (I-SPY 2 `ISPY2-Imaging-Cohort-1-Clinical-Data.xlsx`, `Multi-feature-MRI-NACT-Data.xlsx`; I-SPY 1 `I-SPY-1-All-Patient-Clinical-and-Outcome-Data.xlsx`, `SharedClinicalAndRFS.xls`; NACT-Pilot clinical sheet).
   - MAMA-MIA expert masks and nnU-Net weights from Synapse (`syn60868042`, CC BY-NC 4.0; needs a Synapse account): `scripts/cluster/mamamia_download.sh`.
   - Scans are downloaded per patient from the NCI Imaging Data Commons by the pipeline (`idc-index` 0.13.1); nothing to fetch by hand.
3. **Frozen split:** `splits/ispy2_split_v1.csv` (in git; `scripts/make_split.py` documents how it was made; do not regenerate).
4. **Per-patient pipeline** (registration, tumour bed, features, crops): `sbatch --array=0-3 scripts/cluster/pipeline.sbatch` for I-SPY 2, then with `--cohort ispy1` and `--cohort nact`. About 1 min per patient on one GPU.
5. **Four-visit pipeline:** `sbatch --array=0-3 scripts/cluster/long.sbatch` (and per cohort).
6. **Radiomics:** `sbatch scripts/cluster/radiomics.sbatch`.
7. **Feature tables and tabular baselines:** `python scripts/baselines_tier1.py`.
8. **Deep models:** `sbatch scripts/cluster/deep.sbatch --model anchor` (5 seeds; variants via `--model`).
9. **Fusion and freeze:** `python scripts/tier3_analysis.py`; then the gates (`evaluate_test.py`, `evaluate_external.py`, `evaluate_nact.py`) and Level A.

**Expected differences at Level C.** GPU training is not bit-identical across hardware and library versions, so re-trained CNN scores differ slightly from `preds/`; the tabular models, conformal thresholds and all CPU analyses are deterministic. IDC data releases can change; the run used `idc-index` 0.13.1. Registration (ANTs SyN) is seeded but multi-threaded, so features can differ in the last decimals.
