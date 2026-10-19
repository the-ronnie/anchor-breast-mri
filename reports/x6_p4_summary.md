# X6 / P4 summary: a pretrained CNN, and ANCHOR on an abbreviated MRI protocol (19 Oct 2026)

**Jobs.**
- Ada 26009: `anchor_mednet`, 22 h 24 min.
- Ada 26040: `anchor_ap`, 16 h 31 min.
- Ada 27650: NACT-Pilot scoring.

Both use the same Siamese architecture, inputs and recipe as the frozen `anchor` (5-fold OOF + 5 train-refit seeds).
- **X6:** the encoder is initialised from MedicalNet (Med3D ResNet-18, 23 datasets): 102 / 123 tensors loaded; the image channels are inflated from 1 channel and the bed channel starts at 0; encoder learning rate ÷ 3.
- **P4 deep:** the late post-contrast phase is removed (pre, early, bed per visit). It is fused with tab-core-AP, the 13 tabular inputs without the late-phase SER and washout (see [p4_abbreviated.md](p4_abbreviated.md)).

Evaluation: `scripts/x6_deep_variants.py` on train OOF / cal / I-SPY 1 / NACT-Pilot; no I-SPY 2 test data. Its rows for the frozen models reproduce the frozen fused ANCHOR exactly (stacker 0.87 / 0.27, cal 0.786, I-SPY 1 8/82). Full table: [x6_deep_variants.md](x6_deep_variants.md).

## Results (CRC α = 0.10, thresholds from I-SPY 2 cal)

| Model | Cal AUROC | Cal halves: % pCR cleared | I-SPY 1 AUROC | I-SPY 1 missed / residual | I-SPY 1 % pCR cleared | NACT missed / residual |
|---|---|---|---|---|---|---|
| Siamese, scratch (frozen) | 0.708 | 19% | 0.715 | 5/82 | 13% | 2/41 |
| Siamese, MedicalNet init | 0.709 | 10% | 0.727 | 4/82 | 13% | 0/41 |
| Siamese, no late phase | 0.658 | 12% | 0.698 | 1/82 | 10% | 0/41 |
| **ANCHOR (frozen)** | **0.786** | **33%** | **0.847** | **8/82** | **60%** | **0/41** |
| ANCHOR with the MedicalNet CNN | 0.784 | 33% | 0.847 | 10/82 | 63% | 0/41 |
| ANCHOR, abbreviated protocol (tab-core-AP + no-late CNN) | 0.781 | 34% | 0.839 | 8/82 | 47% | 0/41 |

## Conclusions
1. **X6: pretraining does not help.**
   - The MedicalNet-initialised Siamese matches the scratch one in AUROC (0.709 vs 0.708) and clears fewer pCR patients on its own (10% vs 19%).
   - Fused, it adds nothing: the stacker gives it less weight (0.11 vs 0.27) and the fused model is unchanged (0.784 vs 0.786).
   - Together with B5 (four visits) and C7 (the tabular model saturates early), this says the CNN's weak contribution is not a matter of initialisation or input length: the signal it can add beyond volume, bed residue and subtype is small. This matches LIMA (Janse 2025).
2. **P4: the full ANCHOR works without the late phase.**
   - On its own, the no-late CNN is weaker (0.658 vs 0.708).
   - Fused with the 13-feature tabular model, it keeps the I-SPY 2 calibration performance (AUROC 0.781 vs 0.786; 34% vs 33% of pCR cleared).
   - It keeps the guarantee on both external cohorts (I-SPY 1 8/82, the same as frozen; NACT 0/41).
   - It clears fewer I-SPY 1 pCR patients (47% vs 60%: 14 vs 18 of 30). E9 showed how much yield moves between splits, so this 4-patient difference is not a reliable cost.
   - **An abbreviated protocol (pre-contrast + early phase) is enough for a certified rule-out,** which matters for centres that run shorter, cheaper MRI.
3. **The frozen ANCHOR stays the reference.** Neither variant improves on it.
