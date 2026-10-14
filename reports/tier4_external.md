# Tier 4: I-SPY 1 external test (one-shot, 14 Oct 2026)

Pre-registration: [tier4_preregistration.md](tier4_preregistration.md), committed before the unlock.

- **Unlock:** run once with `scripts/evaluate_external.py --unlock`, logged in `test_access_log.csv` at 2026-10-14 11:02 UTC.
- **Models:** frozen at tag `tier3-freeze`.
- **Thresholds:** conformal risk control on the I-SPY 2 calibration split only.
- **Raw results:** `tier4_external.json`; per-patient scores in `preds/ext_ispy1_scores.csv`.

## Cohort

- 117 pre-registered patients; **112** have pCR and HR/HER2 recorded.
- 82 residual disease, 30 pCR (**27% pCR**; I-SPY 2 was 34%).
- Subtypes: HR+/HER2− 54, TN 31, HR+/HER2+ 14, HR−/HER2+ 13.

## Main results (α = 10%, thresholds from I-SPY 2 cal)

| Model | AUROC (95% CI) | Cleared (% of all) | % of pCR cleared | **Observed FNR (95% CI)** | Guarantee held? |
|---|---|---|---|---|---|
| **ANCHOR (fused), primary** | **0.847 (0.77–0.92)** | 26 (23%) | **60%** | **0.098 (0.043–0.183)** | **Yes** |
| ANCHOR-tab-core | 0.835 (0.75–0.91) | 31 (28%) | 70% | 0.122 (0.060–0.213) | Yes (CI includes 0.10) |
| ANCHOR-tab (with BPE features) | 0.819 (0.73–0.90) | 39 (35%) | 70% | 0.220 (0.136–0.325) | **No** |
| B2 published-style (with BPE) | 0.792 (0.70–0.87) | 38 (34%) | 63% | 0.232 (0.146–0.338) | **No** |
| B1 FTV | 0.719 (0.62–0.80) | 47 (42%) | 63% | 0.341 (0.240–0.454) | **No** |
| B5 deep, T3 only | 0.779 (0.68–0.87) | 10 (9%) | 20% | 0.049 (0.013–0.120) | Yes, low yield |
| Siamese deep only | 0.715 (0.61–0.81) | 9 (8%) | 13% | 0.061 (0.020–0.137) | Yes, low yield |
| B3 radiomics | 0.713 (0.60–0.82) | 6 (5%) | 3% | 0.061 (0.020–0.137) | Yes, ~no yield |

At α = 5%, ANCHOR (fused) has FNR 0.073 (0.027–0.152) and clears 33% of pCR patients.

## What this shows

1. **The primary pre-registered claim holds externally.**
    - ANCHOR's certified miss rate transferred from I-SPY 2 to I-SPY 1: observed 9.8% at α = 10%.
    - This is despite a different era, 3–6-phase DCE, site-specific FTV thresholds and a lower pCR rate.
    - It cleared 60% of pCR patients. AUROC 0.847 matches its I-SPY 2 test AUROC of 0.846 (see tier4_final.md).
2. **Models using the cohort-specific BPE / enhancement-fraction features broke the guarantee.**
    - B2 and ANCHOR-tab had observed FNR 0.22–0.23, with CIs excluding 0.10.
    - The pre-specified **transportable** variant (ANCHOR-tab-core) held.
    - So feature definitions that depend on site-specific masks are a concrete failure mode for certified rule-out under shift.
3. **Volume alone (B1) failed badly externally** (FNR 0.34), although it was fine internally (test FNR 0.12).
4. **H4 (Mondrian needed under shift) is not supported.**
    - Per-subtype thresholds were *worse* externally: ANCHOR FNR 0.195 vs 0.098 plain.
    - The HER2+ strata in I-SPY 2 cal are too small (15 / 27 residual cases) for stable per-group thresholds.
5. **Deep-only models stay safe but clear few patients.** Their score distributions do not separate the low-risk tail.

## Important caveats

- **FNR is not the risk for a cleared patient.**
    - With 73% residual-disease prevalence, ANCHOR's NPV on I-SPY 1 is **0.69**: about 3 in 10 cleared patients still had residual disease (in breast or nodes).
    - On I-SPY 2 test, ANCHOR's NPV is 0.76 (B2: 0.61).
    - The certified rule-out is therefore a **triage to biopsy work-up**, not a stand-alone omission rule. Decision curves confirm this: at clinically acceptable risk thresholds (2–10%), no model beats operating on everyone. See [tier4_final.md](tier4_final.md).
- **Small strata.** Subtype-level FNRs have wide CIs (e.g. HR−/HER2+: 6 residual cases).
- **One external cohort**, from the same trial network (I-SPY), older era.
- **Segmenter leakage.** The MAMA-MIA nnU-Net saw I-SPY 1 T0 scans in training. This affects only the nnU-Net-derived features (not used by ANCHOR) and the T0 expert masks (used for the bed). The T3 images are unseen.

Subgroup audit, decision curves, failure cases and re-split variance: [tier4_final.md](tier4_final.md).

## Failure cases (T4.5)

14 residual-disease patients were cleared by ANCHOR at α = 10%: 6 on I-SPY 2 test, 8 on I-SPY 1. Overlays are in [failures/](failures/); features are in [tier4_failures.csv](tier4_failures.csv).

- **Subtype.** 12 of 14 are triple-negative or HER2+, the subtypes with high pCR rates. Their imaging looks like a complete response, but pathology found residual cancer.
- **No visible enhancement.**
    - 6 of 14 have **no** FTV at T3.
    - Most others have < 0.6 mL T3 FTV, scattered in many tiny components (up to 37), and almost none of it inside the tumour bed.
    - So the residue is below or outside what DCE enhancement shows: small foci, non-enhancing residue, or nodal disease. The breast region of interest cannot see these.
- **Registration failure.** 3 of 14 (299840, ISPY1_1161, ISPY1_1164) have registration failure: warped-VOI Dice ≈ 0 and bed overlap with the T3 VOI ≈ 0. The bed prior was misplaced, so the bed features were measured in the wrong place.
    - **Extension X3/X4:** tumour-preserving registration, and a QC rule that sends low-quality registrations to "defer".
- This matches the radiology literature: the post-NAC MRI miss pattern is concentrated in fragmented or non-mass residue and in nodal disease.
- **Next step:** a breast-only label (ypT0/is regardless of nodes) and RCB, where available, to separate "MRI cannot see it" from "it is in the nodes".
