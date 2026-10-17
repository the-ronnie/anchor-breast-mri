# ANCHOR v2 pre-registration (written 17 Oct 2026, before the B5 deep-model results and before any v2 test / external score was computed)

## Why a v2
The four-visit study (B4) found that T1 / T2 trajectory features raise the certified yield of the T3 tabular model (cal halves 34% → 36%, test 38% → 42% in an exploratory comparison) and that a joint staged rule can certify part of the pCR patients at 12 weeks. v2 consolidates these into one pre-specified model, evaluated once.

## Model (fit on I-SPY 2 train only)
- **v2-tab:** L2 logistic regression (same recipe as `scripts/baselines_tier1.py`) on the frozen ANCHOR-tab-core inputs (15 features) + the 7 trajectory features of `scripts/b_longitudinal.py` (ΔFTV T0→T1 and T0→T2, bed residue at T2, persistence T1→T2 and T2→T3, new enhancement T2→T3, radial position of T3 enhancement) + subtype. Missing T1 / T2 features are imputed with the training median (as for all other features).
- **Deep branch (conditional):** the B5 four-visit Siamese model (`anchor_seq`) enters v2 through a logistic stacker on [logit(v2-tab), logit(anchor_seq)] (same construction as the frozen fused ANCHOR) **only if** on the I-SPY 2 cal split its certified yield (200 cal half-splits, CRC α = 10%) is higher than both the frozen Siamese (`anchor`) and its own T0 + T3 control (`anchor_t0t3_64`), and the stacked model's cal-halves yield is higher than v2-tab's. Otherwise v2 = v2-tab. This decision uses train / cal data only.
- **Decision rules:** (i) CRC at α = 10% on I-SPY 2 cal (primary); (ii) the joint staged rule of B4 with δ = 0.1 (T2 model = the B4 T2 model; secondary).

## Endpoints
- **Primary:** I-SPY 2 test split, one logged access (`scripts/evaluate_test.py`-style log entry, gate "v2"): observed FNR (Clopper–Pearson 95% CI) and % of pCR cleared at α = 10%, vs the frozen ANCHOR (fused) on the same split.
- **Secondary:** I-SPY 1 external (112 labelled patients), using I-SPY 1 four-visit features from `anchor.longitudinal --cohort ispy1` (I-SPY 1 labels were already unlocked in Tier 4, so this is a transfer analysis, not a fresh external test); staged-rule share certified at T2; per-subtype FNR.
- Thresholds always from I-SPY 2 cal; no refitting on test or external data.

## Not allowed after the first test access
No change to features, model, stacking decision, α or δ; anything else is labelled post hoc.
