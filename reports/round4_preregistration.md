# Round 4 pre-registration: E9 (repeated re-splits) and N10 (new-enhancement deferral flag)

Written 18 Oct 2026, before either analysis was run.

## E9: is the trajectory gain real? Repeated random re-splits of I-SPY 2
- **Why:** F1 found v2's yield gain on the single frozen test split not significant (+10 points, p = 0.21). One split of 175 patients is a weak test.
- **Design:**
  - 200 random re-splits of all 865 I-SPY 2 patients into train / cal / test of the frozen sizes (517 / 173 / 175), stratified by subtype × outcome.
  - In each re-split, fit **tab-core** (15 frozen inputs + subtype) and **v2-tab** (+ 7 trajectory features) on train with the frozen recipe (L2 logistic, `LogisticRegressionCV`, training-median imputation).
  - CRC α = 0.10 on cal; evaluate on test.
  - The deep branch cannot be refit per re-split, so the comparison is tabular vs tabular. That isolates the trajectory features.
- **Endpoints:**
  - Primary: mean paired difference in % pCR cleared on test (v2-tab − tab-core), with the 2.5–97.5 percentiles across re-splits and the share of re-splits where v2-tab clears more.
  - Secondary: mean realised test FNR of each (validity); the same by subtype.
- **Reading:** the trajectory gain is called robust if the mean difference is > 0 and v2-tab clears more in ≥ 80% of re-splits. Re-split percentiles describe split-to-split variation; they are not a confidence interval (training sets overlap).

## N10: a deferral flag for "new enhancement after a strong early response"
- **Why:** X5 found that the 3 I-SPY 1 TN residual cancers newly cleared by v2 shrank strongly by T1 but showed mostly *new* enhancement at T3 (82% of T3 enhancement absent at T2, vs 14–25% typical). The flag below was suggested by those 3 I-SPY 1 cases, so I-SPY 1 cannot test it.
- **Flag (fixed in advance):** early shrinkage ≥ 50% (`pch1_ftv_ml ≤ −50`) **and** new-enhancement fraction at T3 ≥ 0.5 (`chg23_new_frac ≥ 0.5`). Patients without T1 or T2 are not flagged.
- **Rule:** among patients cleared by the certified rule (CRC α = 0.10 on I-SPY 2 cal), defer flagged patients to standard work-up. Deferral can only remove clears, so the miss-rate guarantee is kept.
- **Evaluated on:**
  1. I-SPY 2 train + cal (690; frozen fused scores: out-of-fold for train), primary;
  2. NACT-Pilot (fresh for this flag);
  3. I-SPY 1, descriptive only.
  
  Done for the frozen ANCHOR (fused) and for v2.
- **Endpoints:**
  - Primary: on I-SPY 2 train + cal, among cleared patients, the residual-disease rate in flagged vs unflagged patients, and residual cancers removed vs pCR patients lost.
  - Secondary: the same on NACT-Pilot; how many patients are flagged.
- **Reading:** the flag is useful if flagged cleared patients have a clearly higher residual rate than unflagged ones and it removes at least as many residual cancers as pCR patients it costs. With the expected small counts this is exploratory.
