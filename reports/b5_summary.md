# B5 summary: a four-visit deep model (18 Oct 2026)

**Question.** The tabular four-visit study (B1–B4) showed that T1 / T2 trajectory features raise the certified yield. Does a CNN that sees all four MRI visits do the same?

**Setup.** `src/anchor/models/deep_long.py`; Ada jobs 25353 (anchor_seq, 11 h 57 min) and 25354 (anchor_t0t3_64, 7 h 36 min), one GPU each.
- **Inputs:** 64³ × 1.5 mm crops per visit (pre, early, late, tumour bed), all in T3 space (`anchor.longitudinal`).
- **Four-visit model (anchor_seq):**
  - a shared 3D ResNet-18 encoder per visit;
  - head input = [f₃, f₃ − f₀, m₁(f₁ − f₀), m₂(f₂ − f₀), m₁, m₂], where m marks a missing visit.
- **Control (anchor_t0t3_64):** the same network on T0 + T3 only. This isolates the effect of the mid-treatment visits from the change in crop size and resolution.
- **Reference:** the frozen Tier 3 Siamese, T0 + T3 on 96³ × 1 mm crops.
- **Training protocol:** 5-fold OOF inside train, then 5 train refits (seeds) whose mean scores cal / test, with flip TTA.
- **External scoring:** I-SPY 1 was scored with the saved seed weights (`scripts/score_external_long.py`). Its check re-scores I-SPY 2 cal / test and reproduces the training run to 3 × 10⁻⁸.

## Results
The decision used cal only and was pre-registered in [v2_preregistration.md](v2_preregistration.md). The test and I-SPY 1 columns come from one exploratory, logged look (gate "b5", `scripts/b5_evaluate.py`; full table in [b5_results.md](b5_results.md)). CRC α = 0.10, threshold from I-SPY 2 cal.

| Model | Cal AUROC | Cal halves: % pCR cleared | Test AUROC (95% CI) | Test: missed / residual | Test: % pCR cleared | I-SPY 1 AUROC | I-SPY 1: missed / residual | I-SPY 1: % pCR cleared |
|---|---|---|---|---|---|---|---|---|
| frozen Siamese (T0 + T3, 96³) | 0.708 | 19% | 0.744 (0.67–0.82) | 3/115 | 20% | 0.715 | 5/82 | 13% |
| control (T0 + T3, 64³) | 0.691 | 18% | 0.745 (0.66–0.82) | 5/115 | 30% | 0.695 | 3/82 | 17% |
| four-visit (T0–T3, 64³) | 0.699 | 16% | 0.738 (0.66–0.81) | 5/115 | 17% | **0.638** | 4/82 | **3%** |

## Conclusions
1. **The mid-treatment visits do not help the CNN.** The four-visit model matches its T0 + T3 control on AUROC (cal 0.699 vs 0.691; test 0.738 vs 0.745) and clears fewer pCR patients on cal (16% vs 18%). It failed the pre-registered rule, so it did not enter ANCHOR v2.
2. **It transfers worse.** On I-SPY 1 its AUROC falls to 0.64 and it clears only 3% of pCR patients at the certified threshold. The extra visits give it more site-specific signal to overfit to, since I-SPY 1's visit timing and DCE protocols differ.
3. **The coarser crops are not the problem.** The 64³ × 1.5 mm control is as good as the 96³ × 1 mm frozen Siamese (test AUROC 0.745 vs 0.744).
4. **The same information works as hand-built features.** The trajectory features (ΔFTV, persistence, residue at T2) raise the certified yield of the tabular model by 10 points on the test split (ANCHOR v2, [v2_summary.md](v2_summary.md)).

   With about 500 training patients, a 3D CNN does not learn these changes from four registered visits. Seed noise is large (mean SD of the five seed scores ≈ 0.14 per patient). By contrast, the tabular model saturates by about 200 patients (C7), so hand-built change features are the data-efficient route.
