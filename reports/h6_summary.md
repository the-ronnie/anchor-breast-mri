# H6 summary: is the ANCHOR score prognostic? (19 Oct 2026)

Script: `scripts/h6_prognosis.py` (Cox PH, statsmodels). Full output: [h6_prognosis.md](h6_prognosis.md). The data are I-SPY 1, 112 labelled patients with recurrence-free survival (30 events, median follow-up about 3.9 years). Labels were already unlocked, so this is descriptive (logged, gate "h6").

| Model | HR (95% CI) | Harrell's C |
|---|---|---|
| pCR status only | residual vs pCR 1.58 (0.64–3.89) | 0.54 |
| ANCHOR score only | 1.00 per SD (0.69–1.46) | 0.51 |
| RCB class only | 1.68 per class (1.11–2.52) | 0.64 |
| RCB + ANCHOR | RCB 2.08; ANCHOR 0.67 (0.43–1.04) | 0.66 |
| Residual-disease patients only: ANCHOR | 0.96 (0.60–1.55) | 0.49 |
| Residual-disease patients only: RCB + ANCHOR | RCB 5.21; ANCHOR 0.66 (0.39–1.10) | 0.71 |

## Conclusion
**Negative.** The ANCHOR score carries no prognostic information on recurrence, overall or within residual-disease patients. Pathological burden (RCB) does.
- ANCHOR estimates *whether* residual disease is present at surgery, not how aggressive it is. This fits C5: the residual cancers ANCHOR clears are mostly RCB II–III, and cleared patients do not have better RFS.
- The cohort is small (30 events). In this subset even pCR status is not significantly prognostic (C 0.54), so the analysis can only exclude a strong prognostic effect.
- **For the report:** ANCHOR should not be described as a prognostic tool. Its role is triage of the surgical question.
