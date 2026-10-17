# E1: QIN-Breast feasibility check (17 Oct 2026) — deferred

QIN-Breast (Vanderbilt, Philips 3T; IDC `qin_breast`, 68 patients, DCE + DWI + PET/CT) would be the only external cohort from a site outside the UCSF / I-SPY network. Checked before building a loader:

| Requirement | Status |
|---|---|
| Outcome labels | IDC clinical table `qin_breast_clinical`: 59 patients, `Response` = pCR / non-pCR only |
| Receptor status (subtype) | **Not available**: every ANCHOR model uses subtype, so only a subtype-free variant could be tested |
| Pre-surgery scan | **Not guaranteed**: the third MRI is "either after the second cycle of treatment or at the completion of all treatments"; no per-patient flag in the public data |
| DCE tumour / VOI masks | **None** (the only segmentations are AI / reader masks on FDG PET); FTV, VOI and the tumour bed would need a new segmentation route (e.g. MAMA-MIA nnU-Net at T0 + PE threshold) |
| Size | 59 labelled patients |

**Decision:** deferred. The result would depend on a new, unvalidated mask pipeline, a subtype-free model and an unknown mix of mid-treatment and pre-surgery scans, so it could not test the frozen ANCHOR rule as specified. Revisit only if per-visit timing and receptor status become available.
