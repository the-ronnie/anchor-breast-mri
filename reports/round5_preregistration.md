# Round 5 pre-registration: H1 (automation), H2 (treatment arm and demographics), H3 (staged-rule robustness)

Written 19 Oct 2026, before any H1–H3 result existed. Motivation: [FUTURE_WORK_REVIEW.md](../docs/FUTURE_WORK_REVIEW.md) §0.2. No new look at the frozen I-SPY 2 test split is planned except where a method pools all I-SPY 2 patients over re-splits (H2, H3, as in E9); every outcome access is logged.

## H1: does ANCHOR need an expert tumour outline?
**Pipeline.**
- The frozen pipeline is re-run with `--prior nnunet`: the tumour bed is built from the MAMA-MIA nnU-Net T0 segmentation (each patient's held-out fold) instead of the expert T0 mask. It falls back to the T0 FTV if nnU-Net finds < 0.1 mL.
- Everything else is unchanged (registration, 5 mm dilation, features, crops).
- Cohorts: I-SPY 2 train + cal (690), I-SPY 1 (121), NACT-Pilot (64). Separate output folders; the frozen data are untouched.

**Scores.**
- (a) **Drop-in:** the frozen ANCHOR (tab-core model + Siamese weights + stacker, unchanged) applied to the automatic beds.
- (b) **Refit:** tab-core refit on train with automatic-bed features, fused with the frozen Siamese scored on automatic crops; stacker refit on train OOF.
- Both are calibrated by CRC α = 0.10 on I-SPY 2 cal using automatic-pipeline scores, as an automatic deployment would be.

**Endpoints.**
1. Agreement of the nnU-Net T0 outline with the expert mask (Dice; train + cal).
2. **Primary:** I-SPY 2 cal halves (200), mean FNR and % pCR cleared, automatic vs frozen expert pipeline, on the same patients.
3. External: misses on I-SPY 1 and NACT-Pilot at the cal threshold (Clopper–Pearson), % pCR cleared; vs the expert pipeline.

**Criterion.** The automatic pipeline is called *acceptable* if:
- the cal-halves mean FNR is ≤ 0.10;
- its yield is within 5 points of the expert pipeline;
- the guarantee holds externally (lower CI bound ≤ 0.10 on I-SPY 1 and NACT).

## H2: does the guarantee hold across treatment arms and patient groups?
**Groups (I-SPY 2 clinical table, IDC):**
- **Treatment class:**
  - chemotherapy only (paclitaxel control);
  - HER2-targeted (neratinib; any trastuzumab, pertuzumab or T-DM1 arm);
  - immunotherapy (pembrolizumab);
  - PARP + platinum (ABT-888 + carboplatin);
  - other targeted without HER2 agents (AMG 386, ganitumab, ganetespib, MK-2206).
- **Race:** White / Black / Asian / other or unknown.
- **Age:** < 40, 40–49, 50–59, ≥ 60.
- **Menopausal status:** pre / peri / post / not applicable.
- **MammaPrint:** high-1 / high-2.

**Method.**
1. The E9 re-splits (200 random 517 / 173 / 175 splits of all 865, stratified by subtype × outcome; tab-core refit per split, CRC α = 0.10 on cal). Per group: mean realised FNR on test across re-splits (2.5–97.5 pct) and mean % pCR cleared.
2. Leave-one-treatment-class-out: fit and calibrate tab-core on the other classes (train + cal split 3 : 1), then evaluate on the held-out class.

**Endpoints.** Per-group mean FNR and yield, and leave-one-out FNR (Clopper–Pearson).

**Reading.**
- A group is flagged if its mean FNR exceeds 0.15 (the subtype-level threshold of concern in A3), with its number of residual cases stated.
- Groups with < 30 residual cases in the cohort are descriptive only.
- No per-group thresholds are fitted here (A3 showed they do not transfer).

## H3: is the staged 12-week rule robust?
**Method.**
- The same 200 re-splits as E9 / H2.
- Per split:
  - tab-core (T3 score) refit on train;
  - the B4 T2 model refit on train patients with a T2 scan;
  - the joint staged rule with δ = 0.1 (pre-specified in v2) and δ = ∞ (T3 only), calibrated by CRC α = 0.10 on cal;
  - evaluation on test.

**Endpoints.** Mean total FNR, mean % pCR cleared (total and at T2), and the paired yield difference staged − T3-only.

**Criterion.** The staged rule is *robust* if:
- its mean total FNR is ≤ 0.10;
- it certifies ≥ 5% of pCR patients at T2 on average;
- its total yield is within 5 points of T3-only.

## H4 (added 19 Oct, before any H4 result): can a post-treatment segmenter fix the segmentation shift?
- **Model:** nnU-Net v2 (3d_fullres, 250 epochs, fold "all") trained on the I-SPY 2 *train* T3 scans with the trial's T3 FTV mask as the label. The input is the same as the MAMA-MIA segmenter's: first post-contrast phase, z-scored, 1 mm iso.
- **Prediction:** the I-SPY 2 *cal* T3 scans; no test data.
- **Endpoints** on cal, vs the MAMA-MIA pre-treatment nnU-Net and the tumour-bed features:
  1. share of pCR patients with a predicted "tumour" > 0.1 mL;
  2. Dice vs FTV;
  3. AUROC of the predicted volume for residual disease;
  4. certified yield at CRC α = 0.10 (200 cal halves).
- **Reading:**
  - If the trained segmenter calls "tumour" in < 50% of pCR patients and its volume matches the tumour-bed features in yield, then segmentation failure is a *training-data* problem, fixable with post-treatment labels.
  - Otherwise the tumour-bed approach remains the better route.

## H8 (added 19 Oct, after H2 and before any H8 result): women aged ≥ 60
**Motivation.** H2 found a mean FNR of 0.16 in women ≥ 60, not explained by their subtype mix.

**Part A (descriptive).** On all 865 I-SPY 2 patients, compare women ≥ 60 with < 60:
- the frozen ANCHOR (fused) and tab-core scores (train out-of-fold, cal, test), among residual-disease and among pCR patients;
- key MRI features of residual-disease patients (T0 / T3 FTV, change, bed residue and its fraction, T3 FTV inside the bed, BPE proxy);
- treatment class.

Mann–Whitney tests; descriptive only.

**Part B (fix).** Age-mix-weighted CRC: the S2 method with age bands (< 40, 40–49, 50–59, ≥ 60) as groups.
- The target residual mix is estimated label-free from the target's age distribution and I-SPY 2's residual rate per age band.
- Also an age × subtype version (16 cells).
- Calibration pool: I-SPY 2 cal + train out-of-fold (frozen fused scores), as in S2.
- 500 random halves; target scenarios: the I-SPY 2 age mix, ≥ 60 ×2, ≥ 60 ×3, ≥ 60 ×0.5 (a younger population).
- Endpoint: mean target FNR and % pCR cleared under pooled vs age-mix-weighted vs age × subtype weighted CRC.

**Criterion.** Age-mix weighting is *useful* if:
- it keeps the mean target FNR ≤ 0.10 in every scenario;
- pooled CRC exceeds 0.10 in at least one older scenario;
- it costs ≤ 5 points of yield at the I-SPY 2 mix.

I-SPY 1 (few women ≥ 60) is described only.
