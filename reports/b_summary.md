# B1–B4 summary: the four-visit study (T0 → T1 → T2 → T3) (17 Oct 2026)

Pipeline: `src/anchor/longitudinal.py` (Ada jobs 24250 / 24254, 16–17 Oct): **865 / 865 patients, 0 errors** (T1 850, T2 826, all four visits 815). Validation: the 46 non-registration T0 / T3 features shared with the frozen pipeline are identical; direct T0 → T3 bed within ≈ 1%; chained vs direct bed Dice 0.91 (pilot). Analyses: `scripts/b_longitudinal.py` (~10 s on a laptop). Full output: [b_longitudinal.md](b_longitudinal.md); figures: ![B3](fig_b3_segshift.png) ![B1](fig_b1_trajectories.png)

## B3: a pre-treatment segmenter across treatment
The MAMA-MIA nnU-Net (held-out folds) segments the tumour well before treatment, but its agreement with the real enhancing tumour collapses as NAC proceeds, while it keeps reporting "tumour":

| Visit | pCR patients with a predicted "tumour" > 0.1 mL | Median Dice vs UCSF FTV |
|---|---|---|
| T0 (pre-treatment) | 100% | 0.64 |
| T1 (≈ 3 weeks) | 96% | 0.49 |
| T2 (≈ 12 weeks) | 93% | 0.08 |
| T3 (pre-surgery) | 90% | 0.008 |

The break happens between T1 and T2, i.e. once most of the tumour has responded; HR−/HER2+ (the subtype with most pCR) shows the largest drop in false positives but still 84% at T3. Segmentation-first approaches are unusable after the first weeks of treatment.

## B1: tumour trajectories
- Median FTV falls ≈ 40× in pCR patients (10.6 → 3.5 → 0.7 → 0.3 mL) and ≈ 17× with residual disease (15.7 → 8.7 → 2.2 → 0.9 mL); the gap opens at T1 in every subtype.
- Single features (AUROC for residual disease): early change ΔFTV T0→T1 0.68 (vs Onishi 2023's 0.74 on a high-quality subset), bed residue rises with each visit (T1 0.68, T2 0.72, T3 0.74), persistence of enhancement T2→T3 0.71.
- **Four trajectory phenotypes** (k-means on relative FTV and persistence, 761 patients with all visits): early fast shrinkers (FTV down ≈ 4× by T1; 46% pCR; HER2+ over-represented, 41% vs 25% overall), late deep shrinkers (little change at T1, ≈ 10× by T3; 28%), moderate shrinkers (≈ 4× by T3; 42%), and slow / non-shrinkers (≈ 3× by T3; 9% pCR; 48% HR+/HER2−). FTV shrinkage alone does not order the pCR rate: the moderate group has more pCR than the late deep group, consistent with residue that enhancement volume does not capture.
- The 4 wrongly cleared I-SPY 2 test patients with all four visits fall in four different phenotypes: the misses do not share a trajectory.

## B2: shrinkage pattern and spatial change
- The best spatial-change features are about persistence: Dice / persistence of enhancement between consecutive visits after registration (T2→T3 0.71–0.72, T1→T2 0.68–0.69), and how far the residual sits from the original tumour centre (0.67–0.68).
- Among ANCHOR-cleared patients (cal + test, 54; 16 residual), the wrongly cleared residual cases kept more of their T2 enhancement at T3 (median persistence 0.10 vs 0.02) and their residual enhancement sat further from the original tumour centre (3.4 vs 2.6 original radii): faint, scattered, persistent foci, not a shrinking core.

## B4: certify at 12 weeks, otherwise wait for T3
A T2 model (T0–T2 features + subtype) reaches AUROC 0.79 (cal) / 0.82 (test).
- **Union-bound split** (α₂ + α₃ = 10%) is valid but too conservative: certifying at T2 costs more yield than it gains.
- **Joint one-parameter rule** (clear at T2 if s₂ < λ − δ, otherwise at T3 if fused < λ; CRC on the combined miss indicator) keeps the total FNR at α without a union bound. With δ = 0.1: **18% of pCR patients are certified already at T2** (cal halves; 10% on test) with total FNR 0.095 and total yield 29% (vs 32% T3-only; test 35% vs 32%). With δ = 0, 24% are certified at T2 but total yield drops to 27%.
- Clinical reading: about half of the patients that the T3 rule would eventually clear can be identified at 12 weeks with the same overall miss rate, which matters for adaptive designs such as I-SPY 2.2.

## Trajectory features at T3
Adding T1 / T2 trajectory features (ΔFTV at T1 and T2, bed residue at T2, persistence, new enhancement, radial position) to the frozen ANCHOR-tab-core inputs: cal AUROC 0.774 → 0.793, certified yield (α = 10%) 34% → 36% on cal halves and 38% → 42% on test, FNR unchanged (0.061 on test). A modest but consistent gain — the first imaging addition that moved the certified yield, unlike the deep branch (Tier 3) and decision-focused training (A2).
