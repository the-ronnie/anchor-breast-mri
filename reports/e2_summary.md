# E2 summary: second external test on Breast-MRI-NACT-Pilot (16 Oct 2026)

Pre-registration: [e2_nact_preregistration.md](e2_nact_preregistration.md) (written before the outcome sheet was evaluated). Full table: [e2_nact.md](e2_nact.md); raw: `e2_nact.json`; per-patient scores: `preds/ext_nact_scores.csv`. Both reads of the outcome sheet are logged in `test_access_log.csv` (16 Oct tabular; 17 Oct deep / fused added).

**Cohort.** UCSF NACT pilot (TCIA / IDC), T0 = first MRI, T3 = last MRI before surgery, processed with the frozen pipeline on the laptop (CPU, no nnU-Net): 64 processed, all ≥ 3 phases; **46 labelled** with receptor status (41 residual, 5 pCR; HR+/HER2− 21, TN 11, HR+/HER2+ 9, HR−/HER2+ 5). Excluded as pre-registered: 16 without receptor status, 2 without pathology. pCR = no residual tumour at pathology and no positive nodes.

**Results (thresholds from I-SPY 2 cal, no recalibration).**

| Model | AUROC | α = 10%: missed / residual (FNR, 95% CI) | pCR cleared | α = 5%: FNR |
|---|---|---|---|---|
| **ANCHOR (fused), primary** | 0.951 | 0 / 41 (0.000, 0–0.086) | 1 / 5 | 0.000 |
| ANCHOR-tab-core | 0.980 | 0 / 41 (0.000, 0–0.086) | 3 / 5 | 0.000 |
| Siamese deep only | 0.824 | 2 / 41 (0.049) | 0 / 5 | 0.024 |
| B5 deep T3 only | 0.868 | 1 / 41 (0.024) | 0 / 5 | 0.000 |
| ANCHOR-tab (with BPE) | 0.951 | 1 / 41 (0.024) | 3 / 5 | 0.000 |
| B2 published-style | 0.888 | 4 / 41 (0.098) | 2 / 5 | 0.049 |
| B1 FTV | 0.907 | 3 / 41 (0.073) | 2 / 5 | 0.024 |
| B3 radiomics | 0.883 | 1 / 41 (0.024) | 1 / 5 | 0.000 |

## Findings

1. **The miss-rate guarantee held for every model**, including the BPE models that broke on I-SPY 1, and per-subtype (Mondrian) thresholds gave the same or slightly higher FNR.
2. **ANCHOR (fused) and ANCHOR-tab-core missed no residual cancer** (0 / 41 each, upper 95% bound 8.6%), consistent with α = 10% but, with 41 residual cases, not proof that the rate is below 10%. The fused model is more conservative here (1 / 5 pCR cleared vs 3 / 5): the Siamese CNN scores this cohort high (deep-only models clear no pCR patient), which pulls fused scores up.
3. **Yield and AUROC are not interpretable here**: with 5 pCR patients, "3 / 5 cleared" has a 95% CI of 15–95%, and AUROCs of 0.88–0.98 rest on 5 negatives. As pre-registered, NACT-Pilot is a stress test of the miss rate only.
4. **Why the BPE models held here but not on I-SPY 1** (interpretation, post hoc): NACT-Pilot is from UCSF, the same group whose breast-tissue masks and protocol shaped I-SPY 2's analysis, so the BPE proxy probably keeps its meaning; I-SPY 1's multi-site masks did not.
5. **Caveat on independence.** Same image-analysis group as I-SPY 1 / I-SPY 2 and the MAMA-MIA nnU-Net saw NACT T0 scans (not used by these models). Deep scores use the frozen weights; re-scoring I-SPY 1 with the same script reproduced the committed scores to 3e-8, and the fused stacker reproduced its frozen coefficients.
