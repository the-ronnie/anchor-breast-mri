# X8 summary: synthetic acquisition shifts (18 Oct 2026)

**Question.** The guarantee broke on I-SPY 1 for models with site-specific features (Tier 4). It is weaker on Siemens and Philips scanners (C3, E3). Which properties of the acquisition does the frozen ANCHOR depend on?

**Setup.** `scripts/x8_perturb.py` (Ada job 26041, 58 min) + `scripts/x8_eval.py`. Full table: [x8_robustness.md](x8_robustness.md).
- **Perturbations:** 13, applied to the raw crops of both visits of the 173 I-SPY 2 cal patients:
  - noise;
  - slice-thickness blur;
  - lower in-plane resolution;
  - weaker or stronger contrast enhancement;
  - an earlier or later "late" phase;
  - a smooth bias field.
- **Scoring:**
  - **CNN:** the frozen Siamese re-scores the perturbed images.
  - **Tabular:** the tab-core inputs computed from the bed kinetics (PE, SER, washout) shift by the change measured on the crops; mask-based inputs (FTV, shape, bed residue) are unchanged.
  - **Fused:** the frozen stacker combines the two.
- **Threshold:** fixed at its unperturbed value, as a deployed model would use it.
- **Caveat:** this is a paired, in-sample comparison on cal. Unperturbed, the fused rule misses 0.088 on these patients.

## Results (fused ANCHOR)

| Shift | Miss rate (unperturbed 0.088) | % pCR cleared (unperturbed 32%) |
|---|---|---|
| Noise, up to 0.2 × pre-contrast SD | 0.096 | 34–37% |
| Slice blur 1.5 / 3 mm | 0.079 / 0.070 | 27% |
| In-plane resolution ½ / ⅓ | 0.070 | 24–25% |
| Enhancement ×0.7 / ×1.3 | 0.070 / 0.096 | 31–32% |
| Late phase earlier (×0.5) / later (×2) | 0.096 / 0.079 | 37% / 24% |
| Bias field 10–20% | 0.079–0.088 | 32% |

## Conclusions
1. **No simulated acquisition shift breaks the guarantee.** The largest fused miss rate is 0.096, against 0.088 unperturbed. AUROC stays at 0.780–0.786.
2. **Degraded images make ANCHOR more cautious, not more dangerous.** Blur, lower resolution, weaker enhancement and a later late phase all raise the scores. ANCHOR then clears fewer patients (yield 24–27%) and misses fewer (0.070–0.079). This is the safe failure direction for a rule-out.
3. **The risky directions are mild:**
   - An earlier late phase raises the tabular model's miss rate to 0.114 and its yield to 41%, because SER rises and washout falls.
   - Stronger enhancement reaches 0.096.

   Both act through the late-phase kinetics, which are the features P4 showed can be dropped at no cost.
4. **The CNN is the most conservative component under every shift** (miss rate 0.035–0.096). On its own it pays for this with yield: 5% of pCR patients cleared when the late phase is later.
5. **So image quality and protocol timing are not what broke the guarantee externally.** Tier 4 and A6 pointed to feature definitions (BPE proxy, site-specific FTV thresholds and VOIs), and S2 to within-subtype differences. X8 rules out the acquisition-quality explanation. Feature definitions and case mix remain the things to check when deploying at a new site.

**Limitations.**
- Masks are fixed. In I-SPY the FTV mask comes from the trial, so a shift that changes how FTV is thresholded is not simulated here; A6 shows that this kind of shift does matter.
- The perturbations are simple models of scanner differences.
