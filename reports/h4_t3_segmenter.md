# H4: a segmenter trained on post-treatment (T3) scans

Pre-registration: [round5_preregistration.md](round5_preregistration.md). nnU-Net v2 3d_fullres, 250 epochs, fold "all", trained on I-SPY 2 train T3 scans with the trial's T3 FTV mask as label; evaluated on I-SPY 2 cal. No test data.

Cal patients with a prediction: 173 of 173 (114 residual, 59 pCR).

## Segmentation (endpoints 1–2)

| Segmenter | pCR patients with "tumour" > 0.1 mL | Dice vs FTV, median (IQR) | Dice vs FTV, residual only |
|---|---|---|---|
| post-treatment nnU-Net (H4) | 95% (56/59) | 0.09 (0.01–0.25) | 0.14 |
| MAMA-MIA pre-treatment nnU-Net | 93% (55/59) | 0.01 (0.00–0.14) | 0.05 |
| trial FTV (the label itself) | 66% (39/59) | – | – |

## As a rule-out score (endpoints 3–4; CRC α = 0.10, 200 random cal halves)

| Score | n | AUROC | Mean FNR | % pCR cleared |
|---|---|---|---|---|
| post-treatment nnU-Net volume (H4) | 173 | 0.595 | 0.087 | 12% |
| MAMA-MIA nnU-Net T3 volume | 173 | 0.563 | 0.096 | 9% |
| tumour-bed residue (bed_resid_ftv_ml) | 173 | 0.714 | 0.075 | 17% |
| trial T3 FTV | 173 | 0.662 | 0.090 | 23% |
| frozen tab-core (bed features) | 173 | 0.774 | 0.098 | 34% |
| frozen ANCHOR | 173 | 0.786 | 0.097 | 33% |

## Reading (pre-registered rule)

- Post-treatment segmenter calls "tumour" in 95% of pCR patients (criterion < 50%).
- Its yield vs the tumour-bed residue: -5 points ("matches" taken as no more than 5 points lower; this cut-off was fixed when writing this script, before the H4 predictions existed); vs the full tab-core model: -23 points.
- Note: the label itself (trial FTV) exceeds 0.1 mL in 66% of pCR patients, so a segmenter that learns FTV perfectly cannot go far below that on endpoint 1.
- **The tumour-bed approach remains the better route.**
