# A4 summary: certifying the share of cleared patients who still have cancer (16 Oct 2026)

Script: `scripts/a4_false_omission.py` (~2 s). Full tables: [a4_false_omission.md](a4_false_omission.md); figure: ![A4](fig_a4_false_omission.png)

**Why.** The Tier 2–4 guarantee bounds the miss rate (FNR: share of residual-disease patients who get cleared). With ~66–73% residual-disease prevalence, an FNR of 10% still leaves 25–35% of *cleared* patients with residual disease (NPV 0.65–0.75). The number a surgeon or patient asks for is that false-omission rate (FOR = 1 − NPV), which depends on prevalence.

**Method.** Conformal selection (Jin & Candès 2023): a conformal p-value per new patient for the null "residual disease" (from the calibration patients with residual disease), then Benjamini–Hochberg over the batch of new patients at level q. It guarantees E[FOR] ≤ q when calibration and new patients come from the same population. Decisions are made for a batch of patients at once.

## Findings

1. **The guarantee holds within a population.** On 200 re-splits of I-SPY 2 cal + test, and on 50/50 splits within I-SPY 1, the mean realised FOR stays at or below q for every model and every q (e.g. ANCHOR fused q = 0.15 → FOR 0.116; I-SPY 1 local q = 0.20 → 0.112).
2. **Surgery-grade NPV is out of reach with T3 DCE-MRI.** Holding FOR at ≤ 10% (NPV ≥ 0.90) clears only 3–4% of pCR patients, and nobody in ~80% of batches; at q = 0.15 ANCHOR clears 9% of pCR patients (4% of all). Only at q = 0.30 does the yield (52% of pCR) match the FNR rule, whose realised FOR is ≈ 0.30 anyway. This quantifies the Tier 4 decision-curve finding: a rule-out that would justify skipping surgery directly does not exist here; the defensible use is triage to biopsy.
3. **ANCHOR still beats the baselines at every q.** At q = 0.20 on I-SPY 2: ANCHOR fused 19% and ANCHOR-tab-core 21% of pCR patients cleared vs B2 14% and clinical-only 10%.
4. **FOR control breaks under shift, unlike FNR control.** Calibrating on I-SPY 2 and selecting on I-SPY 1 gives realised FOR 0.35–0.50 at q = 0.10–0.20 for every model. The FOR depends on prevalence (I-SPY 1: 73% residual vs 66%) and on the whole score distribution, so it is not protected the way the class-conditional FNR guarantee is. A new site must calibrate FOR locally (A1-style), and with 56 local calibration patients the yield is tiny (2–13% of pCR at q ≤ 0.20).
5. **Errors concentrate in TN and HER2+ again.** Among ANCHOR's cleared patients on I-SPY 2 (q = 0.15) the FOR is 0.39 in TN vs 0.14–0.19 in HER2+ subtypes (small counts; per-subtype numbers are noisy).

## Take-away for the report

FNR control is the right primary guarantee for a triage rule because it transfers across cohorts (Tier 4) and can be re-certified locally (A1). FOR control answers the patient's question but, with post-NAC DCE-MRI alone, only for a handful of patients and only with local calibration. Better imaging evidence (mid-treatment trajectory, DWI) or a biopsy step (A5) is needed to raise NPV.
