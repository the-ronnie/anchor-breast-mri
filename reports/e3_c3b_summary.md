# E3 + C3b summary: held-out sites / vendors, and label-free harmonisation (17 Oct 2026)

Scripts: `scripts/e3_internal_external.py`, `scripts/c3b_harmonisation.py` (laptop, seconds). Tables: [e3_internal_external.md](e3_internal_external.md), [c3b_harmonisation.md](c3b_harmonisation.md).

## E3: internal–external validation (five extra "new site" tests from I-SPY 2)
Models were fit and calibrated on I-SPY 2 patients outside a held-out group (IDC collection or scanner vendor) and every held-out patient was scored once.

| Held-out group (n) | ANCHOR-tab-core: missed / residual = FNR (95% CI) | % pCR cleared |
|---|---|---|
| acrin_6698 collection (232) | 13 / 158 = 0.082 (0.045–0.137) | 50% |
| ispy2 collection (633) | 26 / 413 = 0.063 (0.042–0.091) | 29% |
| GE scanners (555) | 18 / 371 = 0.049 (0.029–0.076) | 24% |
| Siemens scanners (212) | 19 / 130 = 0.146 (0.090–0.219) | 55% |
| Philips scanners (98) | 12 / 70 = 0.171 (0.092–0.280) | 46% |

- **Across trial-site collections the guarantee transfers in both directions** (FNR 0.063–0.082 < α), even when training on only 143 acrin_6698 patients.
- **Across scanner vendors it holds for GE but not for Siemens / Philips** (point estimates 0.15–0.17; CIs still include 0.10). This is the out-of-sample version of the C3 finding: vendor, not site, is the weak axis of the guarantee.
- **The BPE features do not break inside I-SPY 2** (ANCHOR-tab with BPE behaves like tab-core in every held-out group), consistent with A6: BPE broke on I-SPY 1 because its *mask definition* changed, not because of site or vendor.

## C3b: label-free ComBat-style harmonisation
Per feature, batch location / scale shifts were removed while keeping subtype effects, using only unlabelled patients (batches: vendors inside I-SPY 2; each external cohort as its own batch).

- **It repairs the BPE breakage on I-SPY 1 without any labels**: ANCHOR-tab FNR 0.220 → 0.061, B2 0.232 → 0.098, ANCHOR-tab-core 0.122 → 0.061, at a yield cost (70% → 37% of pCR cleared). This is a label-free alternative to local recertification (A1) for large technical shifts.
- **It hurts when the new batch differs in case mix**: on NACT-Pilot (89% residual disease) harmonisation removes a real difference along with the technical one, and B2's FNR rises 0.098 → 0.195 (ANCHOR-tab-core 0 → 2 / 41 missed).
- **Within I-SPY 2 vendors it changes little** (Siemens ANCHOR-tab-core 0.146 → 0.146; Philips 0.171 → 0.157); the vendor gap is not a simple location / scale shift of the features.

**Take-away.** Harmonisation is not a safe default (it assumes batches differ only technically), but when a large definition shift is suspected (A6 flags it) it can restore the guarantee before any local labels exist; local recertification (A1) and monitoring remain the general tools. Vendor-level protection needs vendor-aware calibration or local data.
