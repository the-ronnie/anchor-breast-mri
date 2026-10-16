# C5 summary: how bad are the misses? RCB and recurrence on I-SPY 1 (16 Oct 2026)

Script: `scripts/c5_rcb_rfs.py` (< 1 s; reads the I-SPY 1 outcome sheet). Full output: [c5_rcb_rfs.md](c5_rcb_rfs.md); KM curves: ![RFS](fig_c5_rfs.png)

I-SPY 2's public data has pCR only; I-SPY 1 also has the residual cancer burden (RCB) class and recurrence-free survival (RFS). Frozen ANCHOR (fused), α = 10% threshold from I-SPY 2 cal; 112 patients (RCB known for 107).

## Findings

1. **The rule clears patients roughly in order of residual burden.** Share cleared: RCB 0 (pCR) 59%, RCB I 29%, RCB II 10%, RCB III 5%.
2. **But the missed cases are not mostly minimal residue.** Of the 8 residual-disease patients cleared, 2 are RCB I and 6 are RCB II–III. The miss rate for clinically meaningful residue (RCB II–III) is 6/71 = 0.085 (0.032–0.175), barely lower than the any-residue FNR (0.098). The hoped-for "the misses are RCB-I and harmless" does not hold.
3. **The misses are prognostically dangerous.** 4 of the 8 wrongly cleared patients had a recurrence or died within follow-up (vs 6 / 30 pCR patients). They are mostly TN / HER2+ (Tier 4), the subtypes in which residual disease after NAC carries the worst prognosis.
4. **Being cleared is not a good-prognosis label.** 5-year RFS: cleared 65% vs not cleared 72% (log-rank p = 0.33); same pattern for ANCHOR-tab-core and B2. The cleared group mixes pCR patients with aggressive residues that MRI cannot see.
5. **B2 is much worse on the meaningful endpoint**: it misses 16/71 RCB II–III patients (0.225), confirming that the BPE-broken model's misses are not benign either.

## Take-away

The certified rule-out must stay a **triage to biopsy**, not an omission rule, and the biopsy step (A5) is essential exactly for the TN / HER2+ patients the rule clears most. Better imaging of non-enhancing residue (DWI, D3) and the mid-treatment trajectory (B1–B4) are the routes to fewer dangerous misses.
