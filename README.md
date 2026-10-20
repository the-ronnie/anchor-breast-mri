# ANCHOR: certified MRI rule-out of residual breast cancer after chemotherapy

After neoadjuvant chemotherapy, many breast-cancer patients have no cancer left (pathological complete response, pCR), yet all of them have surgery. ANCHOR reads the pre- and post-treatment MRI and selects patients who could go to a biopsy work-up instead, with a **guaranteed cap on the share of residual cancers that are missed** (here 10%).

Course project, *Topics in AI for Healthcare*, IIIT Hyderabad.

## Results
| | I-SPY 2 test (n = 175) | I-SPY 1 external (n = 112) | NACT-Pilot external (n = 46) |
|---|---|---|---|
| Residual cancers missed (target ≤ 10%) | 5.2% | 9.8% (95% CI 4.3–18.3%) | 0 / 41 |
| pCR patients cleared | 32% | 60% | 1 / 5 |
| AUROC | 0.846 | 0.847 | – |

- The guarantee held on both external cohorts and on average over 200 random re-splits.
- It runs fully automatically: an automatic tumour outline works as well as an expert one.
- It is a **triage to biopsy, not a replacement for surgery**: about 25–35% of cleared patients still have some residual disease.

## How it works
1. Register the pre-treatment MRI to the pre-surgery MRI and carry the tumour outline forward as a *tumour bed*.
2. Measure what remains inside the bed (volume, enhancement kinetics) and compare the two scans with a Siamese 3D CNN.
3. Fuse both into one score, and set the decision threshold with **conformal risk control** so that the expected miss rate is ≤ α on new patients.

## Repository
| Path | Contents |
|---|---|
| `src/anchor/` | Pipeline (registration, tumour bed, features, crops), models, conformal risk control, metrics |
| `scripts/` | One script per experiment; cluster job scripts in `scripts/cluster/` |
| `reports/` | Results of every experiment: start at [reports/INDEX.md](reports/INDEX.md) |
| `report/` | Course report draft and figures |
| `preds/` | Frozen per-patient predictions of every model |
| `splits/` | Frozen train / calibration / test split |
| `app/` | Demo app with 9 real cases |
| `docs/` | Proposal, plan, project status and working notes |

## Quick start
```bash
pip install -r requirements.txt
python -m pytest tests/
```
Reproducing the results (from the frozen predictions up to the raw scans): [REPRODUCE.md](REPRODUCE.md).

**Demo.** `pip install gradio`, then `python app/anchor_demo.py`. Pick a case and press Run: the pipeline's saved outputs are replayed step by step, and the certified decision is computed live with an adjustable α.

## Data
Public data only: I-SPY 2 / ACRIN-6698, I-SPY 1 and Breast-MRI-NACT-Pilot from The Cancer Imaging Archive (via the NCI Imaging Data Commons), and MAMA-MIA expert tumour masks (CC BY-NC 4.0). Details: [reports/DATA_CARD.md](reports/DATA_CARD.md). Research prototype, not for clinical use.
