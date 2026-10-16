# Handoff notes: Rohan → Ekansh (16 Oct 2026)

Read [STATUS.md](STATUS.md) first: tiers, results and stop point. Then [FUTURE_WORK_REVIEW.md](FUTURE_WORK_REVIEW.md) for next steps. This file covers what those two do not.

## Where everything is

| What | Where |
|---|---|
| Code + reports + frozen predictions | GitHub `the-ronnie/anchor-breast-mri` (private; ask Rohan to add you). Tag `tier3-freeze` = the model frozen before the I-SPY 1 unlock |
| Handoff folder on Ada | `/share1/rohan.agarwal/handoff/` (login node only). See the list below |
| **Big derived data (crops, features, MAMA-MIA copies)** | **Not on Ada any more.** It was deleted from Rohan's Ada on 15 Oct after the backup. The only copy is Rohan's OneDrive, `ANCHOR_backup_2026-10-14/`: 7 tar archives + `MANIFEST.txt` with sha256 hashes and file counts, all verified. Ask Rohan to share that folder with your IIIT account, then download it straight to *your* Ada with your own rclone (`rclone copy onedrive:... /share1/<you>/...`). Going through a laptop ran at 0.07–0.3 MB/s |
| Proposal (Claude Doc) | `docs/Final_Proposal_When_Can_Surgery_Be_Safely_Avoided.pdf` (repo and handoff folder) |
| Update-1 slides (Mon 12 Oct) | `slides/update1/main.tex` + `main.pdf`. **The 52% figure on that slide was optimistic** (92-patient subset). The full-cohort number is 33–37% at α = 10% |

### Handoff folder contents

| File | Contents |
|---|---|
| `anchor_home.tar` (1.3 GB) | `~/anchor` as it was on Ada on 16 Oct: code, `models/` (anchor + b5_t3 seeds 0–4), `preds/`, `reports/`, `logs/`, `data/{clinical,locked,mamamia}`. **No crops / features.** Those were already deleted; they are in OneDrive |
| `laptop_data_no_crops.zip` (4 MB) | The laptop's `data/`: I-SPY 2 + I-SPY 1 feature JSONs, `features_table.csv` (laptop-only), radiomics CSVs, MAMA-MIA clinical / split / QC sheets and nnU-Net fold metrics (laptop-only), clinical + locked files |
| `Final_Proposal_...pdf` | The proposal |
| `inventory.txt` | What the handoff script found on Ada |
| `SHA256SUMS` | Checksums of all of the above |

## Things not written elsewhere

- **Test-split budget used:**
    - I-SPY 2 test: accessed 4 times (Tier 1 ×2, Tier 2 ×1, final ×1).
    - I-SPY 1: unlocked once (14 Oct).
    - All logged in `reports/test_access_log.csv`.
    - New models should be compared on the same frozen splits; new clean external evidence must come from QIN-Breast / NACT-Pilot / MNJ.
- **Downloads:** use IDC's **GCS** bucket (`source_bucket_location="gcs"`). AWS was about 10× slower from Ada compute nodes and caused the 77 failed patients on 13 Oct.
- **ANTs SyN is not bit-reproducible.** Re-running registration changes bed features by about 1%. Non-registration features are identical.
- **Ada:**
    - `-c 3` per GPU job is enough (GPU-bound). CPUs count as hyperthreads.
    - `/share1` does **not** support ACLs, so the handoff folder is world-readable on Ada.
    - `/share1/rohan.agarwal` is traversable (`o+x`).
- **Ekansh's Synapse account** (`ekansh0301`) was used for the MAMA-MIA download (`~/.synapseConfig` on Rohan's Ada). It is not included here.
- **The deep models need fp16 memory-mapped caches on node `/scratch`.** 865 × 8 × 96³ in float32 does not fit in a 15 GB job.
- **Laptop analysis environment:** a venv with `--system-site-packages` + `openpyxl` + `tabulate`. Scripts run with plain Python; heavy steps run on Ada.

## Open items (Rohan to fill in)

| Item | Status |
|---|---|
| Course final deadline, report format / length, talk date | *(Rohan)* |
| Feedback on update 1 (submitted Mon 12 Oct) | *(Rohan)* |
| MNJ contact person | *(Rohan)* |
| MNJ told the project was selected (A6)? | Not as of 14 Oct (per STATUS). Also ask MNJ about the broken DOI 10.4238/n53tzp26 in their brief |
| Decisions in FUTURE_WORK_REVIEW.md §6 (which items, storage, MNJ ethics, licences) | Pending |

## Cleanup still to do on Rohan's Ada (after Ekansh confirms his copy)

- Remove access: `chmod o-x /share1/rohan.agarwal; chmod -R o-rX /share1/rohan.agarwal/handoff` (ACLs are unsupported, so the setfacl line the script printed does not apply).
- Delete: `~/bin/rclone` (copied 14 Oct, unused), `~/anchor`, `~/envs/{anchor,syn}`, `/share1/rohan.agarwal/handoff`.
