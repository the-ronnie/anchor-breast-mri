# C3 summary: does the guarantee hold per scanner vendor? (16 Oct 2026)

Scripts: `scripts/scanner_table.py` (vendor per patient from the IDC index; label-free) and `scripts/c3_vendor_audit.py`. Full tables: [c3_vendor_audit.md](c3_vendor_audit.md).

Vendor of the pre-surgery DCE: I-SPY 2 GE 556 / Siemens 213 / Philips 98; I-SPY 1 (labelled) GE 76 / Siemens 26 / Philips 10. Every patient was scanned on the same vendor at T0 and T3.

## Findings (ANCHOR fused, α = 10%)

1. **The pooled guarantee is carried by GE scanners.** On 200 re-splits of I-SPY 2 cal + test, the realised miss rate is 0.061 on GE (above α in 14% of splits) but 0.142 on Siemens (76% of splits) and 0.146 on Philips (62%). The threshold is set by the GE majority (64% of patients), whose scores separate residual disease better.
2. **One-shot numbers agree in direction but are too small to judge.** I-SPY 2 test: GE 2/74, Siemens 2/26, Philips 2/15 missed. I-SPY 1 reverses for GE (7/55 = 0.13) with too few non-GE patients (21 and 6 residual) to say anything.
3. **B2 shows the same pattern internally** (Siemens 0.129 vs GE 0.086) and is worse everywhere externally (GE 0.27).
4. **Per-vendor thresholds even out protection inside I-SPY 2, but do not transfer better.** Per-vendor CRC (on cal) gives GE 0.094, Siemens 0.091, Philips 0.132 (Philips often falls back to the pooled threshold: too few residual cases per half-split) at the same overall yield (46% of pCR cleared), but I-SPY 1 FNR rises to 0.146 (the GE threshold is looser). With the OOF-augmented calibration (A3) per-vendor thresholds are conservative everywhere (all vendors ≤ 0.07; 30% cleared) and keep I-SPY 1 at 0.098 / 60%.
5. **Implication.** Vendor is a stronger driver of uneven protection than expected; a site with mostly Siemens or Philips scanners (e.g. a new Indian centre) should not rely on the pooled threshold. This is another argument for local recertification (A1) and for vendor-aware calibration (Mondrian by vendor would have ≥ 60 residual cases per vendor in train + cal, unlike the HER2+ subtypes in A3).
