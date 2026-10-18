# R1 summary: ANCHOR vs the radiologist (18 Oct 2026)

**Question.** In current practice the radiologist's MRI reading is the comparator. A radiologic complete response (rCR: no measurable tumour on the pre-surgery MRI) is read as "probably pCR". Does ANCHOR do better than that, the same, or something different?

**Data.** I-SPY 1, 111 labelled patients (82 residual, 29 pCR) with the radiologist-measured MRI longest diameter (LD) at all four visits, from the trial's clinical sheet. LD spans all disease, invasive cancer and DCIS. I-SPY 2 public data has only the baseline LD, so this analysis is I-SPY 1 only.
- ANCHOR thresholds are the frozen ones (CRC α = 0.10 on I-SPY 2 cal).
- The I-SPY 1 labels were unlocked in Tier 4, so this is a descriptive comparison, logged as gate "r1_radiologist".

Script: `scripts/r1_radiologist.py`. Full output: [r1_radiologist.md](r1_radiologist.md).

## Results

| Rule | Cleared | Missed / residual = FNR (95% CI) | pCR cleared | NPV | Misses with RCB II–III |
|---|---|---|---|---|---|
| Radiologist: rCR (LD = 0) | 19 | 6/82 = 0.073 (0.027–0.152) | 45% | 0.68 | 4 |
| ANCHOR (fused), certified | 25 | 8/82 = 0.098 (0.043–0.183) | 59% | 0.68 | 6 |
| ANCHOR (fused), threshold matched to the radiologist's yield* | 19 | 6/82 = 0.073 | 45% | 0.68 | 5 |
| **rCR and ANCHOR both clear** | 11 | **2/82 = 0.024 (0.003–0.085)** | 31% | **0.82** | 1 |
| rCR or ANCHOR clears | 33 | 12/82 = 0.146 | 72% | 0.64 | 9 |

\* Threshold chosen on I-SPY 1 outcomes, so this row is descriptive only.

| Score | AUROC (95% CI) | DeLong p vs ANCHOR |
|---|---|---|
| ANCHOR (fused) | 0.842 (0.76–0.92) | |
| Radiologist pre-surgery LD | 0.730 (0.61–0.85) | 0.08 |
| Radiologist LD change T0→T3 | 0.736 (0.62–0.86) | 0.11 |
| Automated pre-surgery FTV | 0.718 (0.62–0.81) | 0.008 |

Mid-treatment response, AUROC for residual disease:

| Visit | Radiologist LD change | Automated FTV change |
|---|---|---|
| T1 (early) | 0.63 | 0.70 |
| T2 (inter-regimen) | 0.64 | 0.76 |

## Conclusions
1. **ANCHOR works at the radiologist's level, fully automatically, with a threshold fixed in advance on another cohort.**
   - At the same yield it makes exactly as many misses as rCR (6/82 each), with RCB II–III among the misses 5 vs 4.
   - At its certified threshold it clears more pCR patients (59% vs 45%) for two more misses, staying inside the 10% guarantee.
   - Over the whole score range it ranks patients better than the radiologist's diameter (AUROC 0.84 vs 0.73, p = 0.08).
2. **The two make different mistakes.**
   - Only 11 of the 33 patients cleared by either rule are cleared by both, and 4 vs 6 of their missed residual cancers are distinct.
   - **Requiring both to agree misses 2 of 82 residual cancers (2.4%), with NPV 0.82, the highest of any rule in the project, while still clearing 31% of pCR patients.**
   - This combination needs no new statistics: it clears a subset of ANCHOR's cleared patients, so its miss rate can only be lower and ANCHOR's certified guarantee carries over automatically.
   - Clinically, this is ANCHOR as a second reader. It turns the "triage to biopsy" framing (NPV ≈ 0.7) into a rule worth discussing for de-escalation trials.
3. **Volume beats diameter during treatment.** The automated FTV change predicts residual disease better than the radiologist's LD change at 3 weeks (0.70 vs 0.63) and at 12 weeks (0.76 vs 0.64). This supports the trajectory features and the staged 12-week rule (B4, v2).
4. **Automated and radiologist diameters agree moderately** (Spearman ρ 0.68 at baseline, 0.46 pre-surgery).
   - The automated LD is shorter (median 10 vs 22 mm pre-surgery) because it measures the largest enhancing component above the FTV threshold.
   - The radiologist spans all disease, including DCIS and gaps of normal tissue.
   - Neither diameter alone is a good rule-out score (AUROC 0.70–0.73).

**Limitations.**
- I-SPY 1 only (n = 111), with one radiologist reading per patient from the trial record.
- The I-SPY 1 labels were already known from Tier 4.
- The "both agree" rule was found here, so its yield and NPV are post hoc estimates. Its miss rate is guaranteed by construction, but the figures would need confirming on another cohort with radiologist readings.
