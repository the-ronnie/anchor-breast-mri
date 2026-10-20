# Handoff notes: Rohan → Ekansh (16 Oct 2026)

Read [STATUS.md](../STATUS.md) first: tiers, results and stop point. Then [FUTURE_WORK_REVIEW.md](../FUTURE_WORK_REVIEW.md) for next steps. This file covers what those two do not.

## Where everything is

| What | Where |
|---|---|
| Code + reports + frozen predictions | GitHub `the-ronnie/anchor-breast-mri` (private; ask Rohan to add you). Tag `tier3-freeze` = the model frozen before the I-SPY 1 unlock |
| Handoff folder on Ada | `/share1/rohan.agarwal/handoff/` (login node only). See the list below |
| **Big derived data (crops, features, MAMA-MIA copies)** | **Not on Ada any more.** It was deleted from Rohan's Ada on 15 Oct after the backup. The only copy is Rohan's OneDrive, `ANCHOR_backup_2026-10-14/`: 7 tar archives + `MANIFEST.txt` with sha256 hashes and file counts, all verified. Ask Rohan to share that folder with your IIIT account, then download it straight to *your* Ada with your own rclone (`rclone copy onedrive:... /share1/<you>/...`). Going through a laptop ran at 0.07–0.3 MB/s |
| Proposal (Claude Doc) | `docs/Final_Proposal_When_Can_Surgery_Be_Safely_Avoided.pdf` (repo and handoff folder) |
| Update-1 slides (Mon 12 Oct) | `slides/update1/main.tex` + `main.pdf`. **The 52% figure on that slide was optimistic** (92-patient subset). The full-cohort number is 33–37% at α = 10% |

### OneDrive backup: `ANCHOR_backup_2026-10-14/` (Rohan's IIIT OneDrive; ask him to share it)

All archives are uncompressed tars. Each was downloaded back after upload and sha256-verified. Restore with `tar xf <archive>` inside the target directory.

| Archive | Size | Restores to | Contents | Needed for |
|---|---|---|---|---|
| `anchor_derived_ispy2.tar` | 7.5 GB | `~/anchor/data/derived` | 865 feature JSONs, **865 crops (96³ npz)**, radiomics.csv, qc/, logs/ | Everything (baselines, deep models, T1/T2 extension) |
| `anchor_derived_ispy1.tar` | 1.0 GB | `~/anchor/data/derived_ispy1` | 121 feature JSONs (incl. nnU-Net keys), 121 crops, radiomics.csv, qc/ | External test, failure figures |
| `anchor_mamamia_share.tar` | 1.2 GB | `~/anchor/data/mamamia_share` | 1,215 MAMA-MIA expert masks + nnU-Net weights zip (the copy the pipeline reads) | Pipeline (bed prior, nnU-Net) |
| `share1_anchor.tar` | 1.2 GB | `/share1/<you>/anchor` | Original MAMA-MIA download: weights, expert masks, info files, splits, QC scores | Backup / metadata |
| `anchor_models.tar` | 1.3 GB | `~/anchor/models` | `anchor_seed0-4.pt`, `b5_t3_seed0-4.pt` (also inside `anchor_home.tar`) | Rescoring / extending deep models |
| `anchor_small_files.tar` | 10.6 MB | `~/anchor/` | src, scripts, tests, splits, reports, data/{clinical,locked,mamamia} as of 14 Oct (superseded by GitHub + `anchor_home.tar`) | Reference only |
| `anchor_derived_tests.tar` | 122 MB | `~/anchor/data/{derived_test,derived_v2test}` | Pilot / v2 test outputs | Not needed |
| `MANIFEST.txt` | – | – | Sizes, sha256, file counts, sources (a copy is in the handoff folder as `ONEDRIVE_MANIFEST.txt`) | Verifying your download |

For a working setup you need `anchor_derived_ispy2.tar`, `anchor_derived_ispy1.tar` and `anchor_mamamia_share.tar` (about 9.7 GB). Code and models come from GitHub + `anchor_home.tar`.

### Handoff folder contents

| File | Contents |
|---|---|
| `anchor_home.tar` (1.3 GB) | `~/anchor` as it was on Ada on 16 Oct: code, `models/` (anchor + b5_t3 seeds 0–4), `preds/`, `reports/`, `logs/`, `data/{clinical,locked,mamamia}`. **No crops / features.** Those were already deleted; they are in OneDrive |
| `laptop_data_no_crops.zip` (4 MB) | The laptop's `data/`: I-SPY 2 + I-SPY 1 feature JSONs, `features_table.csv` (laptop-only), radiomics CSVs, MAMA-MIA clinical / split / QC sheets and nnU-Net fold metrics (laptop-only), clinical + locked files |
| `Final_Proposal_...pdf` | The proposal |
| `inventory.txt` | What the handoff script found on Ada |
| `ONEDRIVE_MANIFEST.txt` | Copy of the OneDrive backup manifest (sha256 for each archive) |
| `SHA256SUMS` | Checksums of all of the above |

## Things not written elsewhere

- **Test-split budget used:**
    - I-SPY 2 test: accessed 4 times (Tier 1 ×2, Tier 2 ×1, final ×1).
    - I-SPY 1: unlocked once (14 Oct).
    - All logged in `reports/test_access_log.csv`.
    - New models should be compared on the same frozen splits; new clean external evidence must come from QIN-Breast / NACT-Pilot (MNJ data is not expected).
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
| Decisions in FUTURE_WORK_REVIEW.md §6 (which items, storage, MNJ ethics, licences) | Resolved 16 Oct except licences (see FUTURE_WORK_REVIEW.md status box) |

## Cleanup still to do on Rohan's Ada (after Ekansh confirms his copy)

- Remove access: `chmod o-x /share1/rohan.agarwal; chmod -R o-rX /share1/rohan.agarwal/handoff` (ACLs are unsupported, so the setfacl line the script printed does not apply).
- Delete: `~/bin/rclone` (copied 14 Oct, unused), `~/anchor`, `~/envs/{anchor,syn}`, `/share1/rohan.agarwal/handoff`.

## Resolved after the handoff (16 Oct 2026, Ekansh)

- **Copy verified.** All needed OneDrive archives were downloaded straight onto Ekansh's Ada account (anonymous share link, no laptop hop), checked against `MANIFEST.txt` (sha256), restored with `scripts/cluster/restore_backup.sh`, and the Tier 1 / Tier 3 scripts reproduce the committed predictions exactly. Rohan's Ada cleanup (above) can go ahead, including removing world-read access on the handoff folder.
- **`anchor_home.tar` and `laptop_data_no_crops.zip` were not needed**: code is on GitHub, models and data/{clinical,locked,mamamia} are in the OneDrive archives.
- **Restore note:** the derived archives contain their top folder (`derived/…`), so they unpack into `~/anchor/data`, not into `~/anchor/data/derived` as the table above suggests; `restore_backup.sh` handles this.
- **MNJ:** data is not expected; the project does not depend on it. The A6 logistics items (deadline, report format, talk date) are still open.

