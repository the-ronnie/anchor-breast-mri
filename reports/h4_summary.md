# H4 summary: training a segmenter on post-treatment scans does not fix the segmentation shift (21 Oct 2026)

Pre-registration: [round5_preregistration.md](round5_preregistration.md) (H4 section, pushed before the run). Training: nnU-Net v2 `3d_fullres`, 250 epochs, fold "all", on the 517 I-SPY 2 train T3 scans with the trial's T3 FTV mask as label (same input as the MAMA-MIA segmenter: first post-contrast phase, z-scored, 1 mm iso); `scripts/cluster/h4.sbatch`, about 23 h on one GTX 1080 Ti. Prediction and evaluation on the 173 I-SPY 2 cal patients: `scripts/h4_t3_segmenter.py evaluate`, `scripts/h4_evaluate.py`. Full output: [h4_t3_segmenter.md](h4_t3_segmenter.md). No test data.

**Question.** Pre-treatment segmenters call "tumour" in 90–93% of pCR patients after chemotherapy (B1–B4). Is that only because they never saw treated breasts? If so, a segmenter trained on post-treatment scans should stop doing it.

## Results (I-SPY 2 cal, 114 residual / 59 pCR)
| Segmenter | pCR patients with "tumour" > 0.1 mL | Dice vs FTV, median (IQR) | AUROC of its volume | % pCR cleared (CRC α = 0.10, 200 cal halves) |
|---|---|---|---|---|
| **Post-treatment nnU-Net (H4)** | **95% (56/59)** | 0.09 (0.01–0.25) | 0.595 | 12% |
| MAMA-MIA pre-treatment nnU-Net | 93% (55/59) | 0.01 (0.00–0.14) | 0.563 | 9% |
| Trial FTV (the training label itself) | 66% (39/59) | – | 0.662 | 23% |
| Tumour-bed residue (one ANCHOR feature) | – | – | 0.714 | 17% |
| Frozen ANCHOR | – | – | 0.786 | 33% |

All rules kept the miss rate at or below α (mean FNR 0.075–0.098).

## Pre-registered reading
| Criterion | Result | Met? |
|---|---|---|
| Calls "tumour" in < 50% of pCR patients | 95% | no |
| Volume matches the tumour-bed features in yield (no more than 5 points lower; cut-off fixed before the predictions existed) | 11.5% vs 16.7%: −5.2 points | no |

**The tumour-bed approach remains the better route.**

## Why
- **The label itself is "positive" in most pCR patients.** The trial's T3 FTV, which the network learned, exceeds 0.1 mL in 66% of pCR patients (median 0.35 mL). After chemotherapy, enhancing tissue is present whether or not cancer remains, so "segment the enhancing tumour" cannot separate pCR from residual disease, however the segmenter is trained.
- **The trained network over-segments that label:** median predicted volume 1.16 mL in pCR patients vs 0.35 mL for FTV; Spearman correlation with FTV 0.40; Dice 0.19 even when FTV > 1 mL.
- It is somewhat better than the pre-treatment segmenter at matching FTV (Dice 0.09 vs 0.01) and as a score (AUROC 0.595 vs 0.563), but far below a single tumour-bed feature.

## Caveats
- **Not fully converged.** Training loss was still falling and the training pseudo-Dice still rising at epoch 250 (nnU-Net's default is 1000 epochs; `data/h4/progress.png`). Longer training would likely raise Dice, but endpoint 1 is bounded by the label (66% of pCR patients have FTV > 0.1 mL), so the main conclusion does not depend on it.
- nnU-Net's own end-of-training validation was stopped: with fold "all" it scores the network on its training scans, which carries no information. The final checkpoint (epoch 250) was used for prediction.
- One configuration (`3d_fullres`, single input channel). A multi-phase input or a pCR-aware label (empty mask for pCR patients) is a different question, not tested.

## Conclusion
Training on post-treatment scans is **not** enough to make segmentation a rule-out tool. The problem is not only that segmenters never saw treated breasts: post-treatment enhancement is present in most cancer-free patients, so a segmentation-first rule clears few of them (12% here vs 33% for ANCHOR). This supports ANCHOR's design: carry the pre-treatment tumour forward as a bed, measure what remains there, and certify the decision rather than the segmentation.

Weights (checkpoint, plans, logs): `models/h4/` on the cluster, backed up as `models_h4.tar`.
