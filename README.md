# ANCHOR
**An MRI rule-out of residual breast cancer after chemotherapy, with a controlled miss rate**

After chemotherapy, many breast-cancer patients have no cancer left (a third in the I-SPY 2 trial), yet all of them have surgery. ANCHOR reads the before- and after-treatment MRI and picks out patients who could go to a biopsy instead, with the threshold set so that the **expected share of missed residual cancers stays at a pre-set 10% target**, checked on separate cohorts.

*Course project, Topics in AI for Healthcare, IIIT Hyderabad. Authors: Ekansh Goyal and Rohan Agarwal.* **Full report: [paper/ANCHOR_report.pdf](paper/ANCHOR_report.pdf).**

## Key results
- **5% of residual cancers missed** on the held-out test set (target: 10%), while clearing 32% of cancer-free patients. A standard (Youden) cut-off misses **31%**.
- **The miss rate stayed within target on two external cohorts**, each tested once under a pre-registered plan: I-SPY 1 missed 9.8%, NACT-Pilot missed 0 of 41.
- **Tumour segmenters fail after chemotherapy:** they mark "tumour" in 91% of cancer-free patients, and still in 95% when trained on post-treatment scans. ANCHOR instead follows the original tumour's *bed*.
- **ANCHOR and the radiologist agreeing** missed only 2 of 82 residual cancers.
- **Fully automatic:** an automatic tumour outline works as well as an expert one.
- **Honest limit:** this is a triage to biopsy, not a replacement for surgery; 25–35% of cleared patients still have some disease.

![Miss rate with 95% CIs across test, external and re-split evaluations](paper/figures/fig_evidence.png)

## How it works
![The ANCHOR pipeline on one patient](paper/figures/fig_pipeline.png)

1. Align the before-treatment MRI to the before-surgery MRI and carry the tumour outline forward as a *tumour bed*.
2. Measure what is left inside the bed and compare the two scans with a Siamese 3D CNN.
3. Combine both into one score, and set the threshold with **conformal risk control**, which sets it so that the expected miss rate on new patients stays at the 10% target.

## What we did
Built on 865 I-SPY 2 patients, tested on 158 external patients, across more than 30 experiments.

| Area | Experiments |
|---|---|
| **Build and freeze** | Baselines, ablations, a frozen model before any test look |
| **Does it transfer?** | Two external cohorts, 200 re-splits, held-out sites and scanners, simulated scanner and protocol changes |
| **Deploying at a new hospital** | Re-setting the threshold with ~30 local patients, live monitoring of the miss rate, correcting for a different patient mix (subtype, age) without outcomes, a fully automatic pipeline, an earlier 12-week decision |
| **Clinical meaning** | Biopsy pathway per 100 patients, how serious the misses are, comparison with the radiologist |
| **Better models?** | Four-visit models, pretrained CNNs, an abbreviated MRI protocol, what the CNN looks at |

**Trustworthiness (FUTURE-AI).** The work is mapped to the 30 recommendations of the FUTURE-AI guideline in [reports/future_ai_checklist.md](reports/future_ai_checklist.md) (11 done, 17 partial, 2 not done), with analyses of fairness, uncertainty, robustness, explanations and sensitivity / specificity ([reports/INDEX.md](reports/INDEX.md) §6b) and quality-control, logging and monitoring code (`src/anchor/qc.py`, `audit_log.py`, `monitor.py`).

Every claim is traceable: the analysis plans were written before seeing results (7 pre-registrations), every look at held-out data is logged, and all headline numbers were re-checked in an audit. All experiments are listed in [reports/INDEX.md](reports/INDEX.md).

## Repository
| Path | Contents |
|---|---|
| `src/anchor/` | Pipeline, models, conformal risk control, metrics |
| `scripts/` | One script per experiment; job scripts in `scripts/cluster/` |
| `reports/` | Results of every experiment ([INDEX](reports/INDEX.md)) |
| `paper/` | Final report (PDF + LaTeX source), working draft and figures |
| `preds/`, `splits/` | Frozen predictions and data split |
| `app/` | Demo app with 9 real cases |
| `docs/` | Proposal, plan and project notes; `docs/future_ai/` (trustworthiness documents: intended use, leaflet, model card, risk register, governance, evaluation plan, regulatory note) |
| `poster/` | Showcase poster (A1) with its build script and figures |

## Quick start
```bash
pip install -r requirements.txt
python -m pytest tests/
```
Full reproduction: [REPRODUCE.md](REPRODUCE.md).

**Data and weights.** Derived data (image crops, feature tables, four-visit features) and all trained weights, including the post-treatment nnU-Net, are archived in two private Hugging Face repositories, available on request: [datasets/Ekansh112/anchor-data](https://huggingface.co/datasets/Ekansh112/anchor-data) (10 archives, 19 GB, with a sha256 manifest) and [Ekansh112/anchor-models](https://huggingface.co/Ekansh112/anchor-models) (frozen ANCHOR weights and model card). Demo: `pip install gradio` then `python app/anchor_demo.py`.

## Data
Public data only: I-SPY 2 / ACRIN-6698, I-SPY 1 and Breast-MRI-NACT-Pilot (The Cancer Imaging Archive), and MAMA-MIA tumour masks. See [reports/DATA_CARD.md](reports/DATA_CARD.md). Research prototype, not for clinical use.
