# H2 / H3 summary: treatment arms, patient groups, and the staged rule over 200 re-splits (19 Oct 2026)

Pre-registration: [round5_preregistration.md](round5_preregistration.md), pushed before the run. Script: `scripts/h23_resplits.py` (laptop, 34 s). It uses the same 200 re-splits as E9: tab-core refit per split, CRC α = 0.10 on cal, results on test. Full output: [h3_staged.md](h3_staged.md), [h2_subgroups.md](h2_subgroups.md). Group data come from the I-SPY 2 clinical table in IDC (`data/derived/ispy2_clinical_extra.csv`).

## H3: is the staged 12-week rule robust? Yes.
| Rule | Mean total FNR | % pCR cleared, mean (2.5–97.5 pct) | % pCR cleared already at T2 |
|---|---|---|---|
| T3 only | 0.095 | 37.2% (23–52) | – |
| **Staged (δ = 0.1)** | **0.096** | 37.1% (23–53) | **10.0%** |

- Paired difference in total yield: −0.1 points (−6.7 to +5.0).
- **The pre-registered criterion is met.** On average the staged rule tells 1 in 10 pCR patients at about 12 weeks instead of before surgery, at the same miss rate and the same total yield.
- This is the robust version of the single-split results (B4 cal halves 18%, v2 test 10%, I-SPY 1 23%, NACT 1/41 missed).

## H2: treatment arm and patient groups

| Group | Patients (residual) | Mean FNR over re-splits | Re-splits with FNR > 0.15 | % pCR cleared | Explained by subtype mix? |
|---|---|---|---|---|---|
| Chemotherapy only | 156 (127) | 0.078 | 8% | 23% | – |
| **HER2-targeted** | 257 (142) | **0.156** | 54% | 51% | **Yes:** 78% of its residual cases are HER2+ (19% overall); the known HER2+ weakness (A3) |
| Immunotherapy (pembrolizumab) | 64 (33) | 0.051 | 16% | 20% | Largely: HER2-negative arm, 76% HR+/HER2− residual |
| PARP + platinum | 62 (36) | 0.081 | 22% | 30% | – |
| Other targeted | 326 (233) | 0.075 | 4% | 32% | – |
| White | 693 (457) | 0.094 | 6% | 38% | – |
| Black | 97 (66) | 0.068 | 10% | 28% | – |
| **Asian** | 57 (37) | **0.174** | 55% | 39% | Partly: 14% HER2-enriched residual (4% overall); small |
| Age < 40 | 184 (124) | 0.046 | 2% | 30% | – |
| Age 40–59 | 547 (354) | 0.094–0.097 | 17–18% | 33–40% | – |
| **Age ≥ 60** | 131 (91) | **0.161** | 51% | 53% | **No:** same subtype mix as overall |
| Menopause "not applicable" | 145 (97) | 0.163 | 52% | 36% | No; a mixed-age category |
| MammaPrint High-2 | 412 (220) | 0.122 | 26% | 40% | Partly (more TN / HER2+) |

**Leave one treatment class out** (fit and calibrate on the other classes, evaluate once on the held-out class):

| Held-out class | Missed / residual = FNR (95% CI) |
|---|---|
| Chemotherapy only | 12/127 = 0.094 (0.050–0.159) |
| HER2-targeted | 19/142 = 0.134 (0.083–0.201) |
| Immunotherapy | 0/33 = 0.000 (0–0.106) |
| PARP + platinum | 2/36 = 0.056 (0.007–0.187) |
| Other targeted | 17/233 = 0.073 (0.043–0.114) |

## Conclusions
1. **Treatment class mostly matters through subtype.**
   - The weak spot is HER2-targeted therapy, which is the HER2+ subtype weakness already known (A3).
   - Immunotherapy patients were protected (0/33 misses when held out), but that arm was HER2-negative and mostly HR+. The TN immunotherapy case relevant to current practice (KEYNOTE-522) is too small here to judge.
   - New drug classes did not, on their own, break the guarantee.
2. **Older patients are a new, unexplained weak spot.**
   - Women aged ≥ 60 had a mean FNR of 0.16, and it exceeded 0.15 in half the re-splits.
   - Their subtype mix is the same as everyone else's, so subtype does not explain it.
   - Age is known before treatment, so it could enter the S2-style mix weighting or a group-conditional threshold. This needs its own test.
   - Possible reasons, not tested: breast density and background enhancement change with age, and older women may receive different regimens.
3. **Asian patients, the group closest to the MNJ population, show a high but very uncertain FNR** (0.17, 37 residual cases). It is partly explained by more HER2-enriched disease.
   - This supports the S2 recommendation: a new Asian / Indian site should re-certify locally (A1) and weight by its subtype mix (S2).
4. **No disparity was seen for Black patients** (0.068, 66 residual cases).
5. **Caution.** Group means pool 200 overlapping re-splits and are descriptive. Every group except White, age 40–59, pre / post-menopausal and the large treatment classes has fewer than about 150 residual cases (see F1 on subgroup precision).
