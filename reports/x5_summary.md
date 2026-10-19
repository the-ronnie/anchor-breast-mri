# X5 summary: what drives ANCHOR? (18 Oct 2026)

No test data. Tabular: `scripts/x5_tabular.py` → [x5_tabular.md](x5_tabular.md). Deep: `scripts/x5_deep_attention.py` (Ada job 26013, 18 min) + `scripts/x5_deep_eval.py` → [x5_deep.md](x5_deep.md). ![Grad-CAM](fig_x5_gradcam.png)

## Tabular (ANCHOR v2, I-SPY 2 train / cal)
- **Strongest inputs** (standardised log-odds of residual disease, bootstrap CI excludes 0):

  | Input | Effect |
  |---|---|
  | persistence of enhancement T2→T3 | +0.34 |
  | HR+/HER2− subtype | +0.33 |
  | bed residue as a fraction of the T0 tumour | +0.32 |
  | early volume change T0→T1 | +0.30 (less shrinkage = more risk) |
  | persistence T1→T2 | +0.21 |
  | HR−/HER2+ and TN subtypes | −0.26, −0.21 |

  The late-phase kinetic features (SER, washout) have coefficients of about 0.
- **The certified yield comes from the trajectory block.** Permuting one feature at a time on cal:
  - the trajectory features together cost about 10 points of yield;
  - the tumour-bed fraction inside the bed costs 3 points;
  - size, shape and kinetics cost nothing individually: their information is redundant.

  AUROC barely moves (≤ 0.02 per feature). This is the point made throughout the project: **features that matter for the certified threshold are not the ones that matter for AUROC.**
- **Who v2 clears additionally.** Compared with tab-core, v2 newly clears 7 cal patients (4 pCR) and 5 I-SPY 1 patients (2 pCR). The trajectory block pushes their scores down more than for patients both models clear (logit −0.76 vs −0.60 on cal).
- **The 3 I-SPY 1 TN residual cancers that v2 newly clears** look like pCR on every trajectory feature the model weights: early shrinkage 57% (TN pCR median 54%), persistence T2→T3 of 0.005 (pCR 0.10), bed residue 0.27 mL at T2.

  They differ on one feature: **82% of their T3 enhancement is new** (not present at T2), against 14–25% in I-SPY 2 TN patients. v2 gives that feature almost no weight (−0.04), because in I-SPY 2 it did not separate the groups. So these misses are residual disease that reappears as new, scattered enhancement after an excellent early response.

  This is anecdotal (n = 3). **Tested in N10 (pre-registered): it does not generalise.** Flagged cleared patients are no more often residual than others ([n10_summary.md](n10_summary.md)).

## Deep (frozen ANCHOR Siamese, I-SPY 2 cal and I-SPY 1)
- ~~**Attention is only moderately focused on the tumour bed.** Grad-CAM puts 5–9% of its mass inside the bed …~~ **Withdrawn (X5b, 19 Oct):** Grad-CAM at layer4 (16 mm cells) proved unfaithful for this network. Occlusion shows the bed carries 19–29% of what the score depends on in 1–3% of the volume, and for a flagged residual cancer the most important region is centred on the residual enhancement ([x5b_summary.md](x5b_summary.md)). The Grad-CAM figure below should not be read as "where the CNN looks".
- **But the bed is what lowers the score.** Blanking the bed raises the predicted residual risk by a median of +0.06 (I-SPY 2) / +0.08 (I-SPY 1). Blanking a same-size control region changes nothing (+0.001; Wilcoxon p = 0.007 / 0.014).
  - The effect is concentrated in the patients ANCHOR clears (pCR cleared +0.08 / +0.16; residual missed +0.11 / +0.18) and is near zero for flagged residual disease (+0.003 / +0.005).
  - In other words, the CNN lowers its score because of what the bed looks like, while high scores come from enhancement elsewhere.
- **Missed residual cancers look like cleared pCR to the network.** Their attention enrichment (2.6× / 2.3×) and occlusion response (+0.11 / +0.18) match the cleared pCR group (2.5× / 1.8×; +0.08 / +0.16), not the flagged residual group (1.7× / 1.5×; +0.003). The CNN sees nothing in these patients that separates them from responders. This fits the Tier 4 finding that 6 of 14 misses had no enhancing tissue at T3.

## Conclusion
Both branches clear patients for sensible, bed-centred reasons (for the CNN confirmed by occlusion in X5b; Grad-CAM was misleading). Their misses are cancers that look like responders on every signal they use. The one lead, new enhancement at T3 after a strong early response, did not hold up when tested on 690 I-SPY 2 patients (N10).
