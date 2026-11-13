# Y4: quantitative evaluation of the explanations (FUTURE-AI Explainability 2; post hoc, descriptive)

Tabular head refit on the frozen train split; reproduces the committed tab-core scores on cal + test (max abs difference 5.6e-16, n = 348). CNN explanations: `reports/x5b_summary.md`.

## 1. Exactness

Contributions + intercept equal the model's log-odds for every patient (max abs error 8.9e-16).

## 2. How much of the final score the tabular explanation covers

R² of the fused logit on the tabular logit: 0.96; agreement of the clear / not-clear decision between tab-core (own CRC threshold) and the fused score: 96.6%. The stacker weights the tabular logit 0.868 and the CNN logit 0.267, so the tabular explanation covers most, not all, of the decision; the rest is explained by the CNN occlusion maps.

## 3. Faithfulness (deletion test)

Replacing the k highest-|contribution| features of each patient by the training median moves the log-odds more than replacing k random features:

| k features removed | Mean |change in log-odds|: top-k | random k | Ratio |
|---|---|---|---|
| 1 | 0.60 | 0.11 | 5.5x |
| 2 | 0.74 | 0.17 | 4.3x |
| 3 | 0.78 | 0.25 | 3.2x |

(For a linear model this is expected by construction; it confirms the implementation and quantifies how concentrated the explanation is.)

## 4. Stability

- **Across refits** (100 bootstrap refits of the training set): coefficient sign agrees with the main fit in 84% of (feature, refit) pairs; a patient's top-3 contributing features overlap with the main fit's by a mean Jaccard of 0.69 (1 = identical).
- **Under input noise** (random 20% error on FTV volumes, 5 draws): the top-3 features of a patient overlap with the noise-free ones by a mean Jaccard of 0.94.

- **Group-level explanation** (7 clinician-facing groups: tumour bed, size now, size before chemo, change with chemo, enhancement pattern, shape, tumour type): a patient's top-2 groups overlap with the main fit's by a mean Jaccard of 0.79 across refits (feature-level top-3: 0.69); the single leading group is the same in 81% of (patient, refit) pairs; under 20% volume noise the top-2 group overlap is 0.94. Grouping helps but does not make the explanation certain, so it should be shown as indicative ('the main contributors were ...'), never as the reason for the decision.
- **Why the feature level is less stable:** correlated inputs trade weight between refits. Absolute correlations in the training data: bed_resid_ftv_ml with bed_resid_frac_of_T0_ftv 0.47; bed_T3_pe_mean with bed_T3_pe_p95 0.85; log_T3_ftv with T3_ftv_ld_mm 0.67; log_T0_ftv with T0_ftv_ld_mm 0.82.

## 5. Clinical coherence of the global explanation

Expected direction written before looking (more residue in the bed, larger or less-shrunk tumour, persisting enhancement, HR+/HER2- subtype raise the chance of remaining cancer; TN and HR-/HER2+ lower it relative to the reference HR+/HER2+ because pCR is more common there).

| Feature | Coefficient (log-odds per SD) | Bootstrap 95% CI | Expected | Coherent? |
|---|---|---|---|---|
| T3_ftv_frac_inside_bed | +0.42 | +0.29 to +0.57 | + | yes (CI excludes 0) |
| bed_resid_frac_of_T0_ftv | +0.42 | +0.30 to +0.50 | + | yes (CI excludes 0) |
| sub_HR+/HER2- | +0.34 | +0.18 to +0.52 | + | yes (CI excludes 0) |
| sub_HR-/HER2+ | -0.27 | -0.44 to -0.12 | - | yes (CI excludes 0) |
| pch_ftv_ml | +0.24 | +0.10 to +0.37 | + | yes (CI excludes 0) |
| sub_TN | -0.16 | -0.31 to +0.05 | - | yes |
| pch_ftv_ld_mm | +0.16 | -0.03 to +0.31 | + | yes |
| bed_resid_ftv_ml | -0.14 | -0.36 to +0.16 | + | NO |
| T3_ftv_ld_mm | +0.10 | -0.03 to +0.21 | + | yes |
| log_T3_ftv | +0.09 | -0.04 to +0.24 | + | yes |
| bed_T3_pe_mean | -0.06 | -0.20 to +0.12 | + | NO |
| bed_T3_pe_p95 | -0.02 | -0.15 to +0.13 | + | NO |

9 of 12 features with a pre-stated expectation have the expected sign; 5 of 12 have a CI that excludes 0. Features not in the table had no pre-stated direction.

## Reading and what remains

- The tabular explanation is exact and covers most of the final score. **At feature level it is only moderately stable across refits** (correlated inputs trade weight), which is why the clinician-facing explanation is given **per group of features** (`anchor.explain.group_contributions`), whose stability is reported in section 4. All features whose bootstrap CI excludes 0 have the pre-stated direction; the three with the opposite sign have CIs that include 0.
- **Not done and why.** (1) A quantitative deletion / insertion test of the CNN occlusion maps needs the frozen weights, which are not on this laptop (they are in the private Hugging Face model repository and on Ada); the script is a small extension of `scripts/x5b_occlusion.py` and should be run on Ada. (2) The qualitative part of Explainability 2 (does the explanation help a clinician, does it raise over-confidence) needs clinicians; it belongs in the usability study with a partner hospital. (3) Explainability 1 (which explanations end-users want) is drafted in `docs/future_ai/` and has to be confirmed with them.
