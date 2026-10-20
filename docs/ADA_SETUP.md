# Ada setup for this project

How we use the IIIT Ada cluster for ANCHOR. Sections 1–6 were **verified live on 12 Oct 2026** on the account used for Tiers 0–4; section 7 adds what was learned on 16 Oct when the project moved to a second account. Last updated 16 Oct 2026.

Commands below write `ssh $ADA ...`: set `ADA` to the SSH alias of **your own** account (e.g. `export ADA=myada`).

The public Ada User Guide is partly **out of date**. The cluster has been upgraded: partitions are now `u22` / `u22-cpu` (no `long` / `short`), the OS is Ubuntu 22.04-era, and the driver is new. Where the guide and this file disagree, trust this file.

Related: [STATUS.md](STATUS.md) · [PROJECT_PLAN.md](PROJECT_PLAN.md) · [CHECKLIST.md](CHECKLIST.md) · [PREFLIGHT_AND_BASELINES.md](history/PREFLIGHT_AND_BASELINES.md)

---

## 1. Rules that affect us

- **Own accounts only.** Ada policy prohibits account sharing, even within one project; each person runs jobs only under their own account. Data moves between people through the project backup (section 7), never by logging into someone else's account or by granting access between accounts.
- **Access.** Key-based SSH to `ada-gw1.iiit.ac.in` from the IIIT LAN or VPN. Never put passwords in files or chats.
- **Scripted access.** Non-interactive remote commands: `ssh -o BatchMode=yes $ADA '…'`.
  - Inline remote commands that read system files can be blocked by local command-permission tools.
  - Run larger remote scripts as `ssh -o BatchMode=yes $ADA 'bash -l -s' < script.sh`.
- **Never use gnode022** (team request). Every job adds `--exclude=gnode022`.
- **Never install with `sbatch --wrap`.** `--wrap` runs under `/bin/sh`, so `source` fails and pip falls back to the system Python and `~/.local`. This happened once on 12 Oct and was cleaned up: `~/.local/bin` and `~/.local/lib` were created by that job and removed; `~/.local/share` is original. Always use a bash script file.

## 2. What we have (verified)

| Item | Value |
|---|---|
| Account / QoS | `research` / `medium` (default) |
| `medium` limits per user | 40 CPUs, 4 GPUs, 125 GB RAM, 20 running jobs, 4-day wall |
| **CPU accounting** | **`-c 10` is counted as 20** (hyperthreads), and `--mem-per-cpu` above 3 GB adds CPUs. So 4 parallel jobs = **`-c 5 --mem-per-cpu=3G` each (15 GB RAM)** |
| GPU partition | `u22` (default): 77 nodes `gnode001–092`, 3–4 GPUs each, 40 CPUs, 128 GB RAM |
| Job defaults on `u22` | Default time 1 h (always set `--time`); max 3 GB RAM per CPU |
| CPU partition `u22-cpu` | **Not allowed for account `research`** (AllowAccounts=devalab). Use `u22` without `--gres` for CPU jobs |
| GPUs | RTX 2080 Ti 11 GB (e.g. gnode043) and GTX 1080 Ti 11 GB (e.g. gnode012). Both work |
| Driver / CUDA | 570.211.01 / CUDA 12.8; torch 2.14.1+cu126 works |
| OS | glibc 2.34 |
| Internet | Login and compute nodes reach AWS S3 (IDC). **PyPI is very slow on compute nodes (~130 kB/s)** |
| SSH compute → login | Fails: compute nodes have no key for `ada-gw1`. `/share1` is **not mounted** on compute nodes |

## 3. Storage (quotas are per user)

**State on 20 Oct 2026 (project account):** `/home2` 36 / 50 GB used (15 GB free) after moving the bulky, re-creatable files to `/share1/$USER/anchor_backup_2026-10-20/` with `scripts/cluster/archive.sh` (tar → file count vs `find` → sha256 → MANIFEST.txt; originals removed only when the counts matched). Moved: all image crops (`data/derived*/crops`, `data/derived*/long/crops`, 13.9 GB) and the 25 experiment checkpoints (`models/{anchor_ap,anchor_mednet,anchor_seq,anchor_t0t3_64,b5_t3}_seed*.pt`, 3.3 GB). Kept on `/home2`: code, env, features, QC, tables, MAMA-MIA copy, the frozen ANCHOR weights (`models/anchor_seed0-4.pt`) and the MedicalNet weights. **Restore** (login node, a few minutes each): `cd ~/anchor && tar xf /share1/$USER/anchor_backup_2026-10-20/<archive>` (`crops_ispy2.tar`, `longcrops_ispy2.tar`, `crops_ispy1.tar`, `crops_nact.tar`, `models_experiments.tar`). Crops are needed only to retrain or re-score a CNN, rebuild demo stages or rerun occlusion. **Off-site copies (21 Oct 2026):** all 10 archives (incl. `misc_extra.tar`, `models_h4.tar`) + MANIFEST are also in the private Hugging Face dataset `Ekansh112/anchor-data` (sha256 of every archive verified against MANIFEST.txt) and on OneDrive. **The `/share1` archives are permanent: never delete them**, even though off-site copies exist (private HF dataset `Ekansh112/anchor-data`, OneDrive); the laptop copy was deleted on 21 Oct 2026 after verification; restore from them for new experiments. The same folder also has `data_small.tar` (all of `data/` except crops) and `models_frozen.tar` (frozen ANCHOR + MedicalNet weights), copies whose originals stay in `~/anchor`. `/share1` also holds the 16 Oct backup (`anchor_backup/`). `~/project` and the `results_backup_*` folders in the home directory are not part of ANCHOR; leave them alone.

Measured on 12 Oct:

| Space | Quota | Free | Visible from | Our use |
|---|---|---|---|---|
| `/home2/$USER` | 50 GB | **≈ 13 GB** (env 5.9 GB, crops growing) | Login + compute | Code (`~/anchor`), env (`~/envs/anchor`), MAMA-MIA copy (`~/anchor/data/mamamia_share`, 0.7 GB), derived data (`~/anchor/data/derived`: features + crops ≈ 7.3 GB when complete) |
| `/share1/$USER` | 100 GB (and **≈ 3,000 files**) | ≈ 86 GB | **Login node only** | Original MAMA-MIA download (`anchor/mamamia`: weights, 1,215 expert masks, info files) |
| `/scratch` (node-local) | ≈ 1.8 TB | ≈ 1.3 TB | That node only, purged after 7 days | Raw DICOM during pipeline runs (`/scratch/$USER/anchor/pipeline/shardK/chunkN`), deleted after each batch |
| `/ssd_scratch` (node-local) | 880 GB | ≈ 555 GB | That node only | Optional fast copy for training |

## 4. Environments

- **Main env:** `~/envs/anchor`, built with `module load u22/python/3.12.4` and a venv. **Its Python only exists on compute nodes**: run it inside `srun` / `sbatch`, never on the login node.
  - Installed: torch 2.14.1+cu126, MONAI 1.6.1, nnU-Net v2, ANTsPy 0.6.3, SimpleITK 2.5.6, highdicom 0.28.2, idc-index 0.13.0, pydicom, nibabel, dcm2niix, scikit-learn, statsmodels, MAPIE, pandas, openpyxl, matplotlib, pytest.
  - **PyRadiomics is not installed** (no cp312 wheel); `anchor.features.radiomics_lite` replaces it.
- **Small env:** `~/envs/syn` (system Python 3.9 on the login node). Holds `synapseclient` and idc-index for login-node tasks only. Synapse token: `~/.synapseConfig` (Ekansh's Synapse account `ekansh0301`); never print it.
- Build or install recipe: `scripts/cluster/env_build.sbatch` (installs inside a GPU job; caches on `/scratch`).

## 5. How we run things

- **Sync code:** `tar czf x.tgz src scripts …` locally, then `ssh -o BatchMode=yes $ADA 'tar xzf - -C ~/anchor' < x.tgz`.
- **Pipeline shard** (1 GPU, 5 CPUs, 3 GB/CPU, 2-day limit):
  ```bash
  ssh -o BatchMode=yes $ADA 'cd ~/anchor && sbatch -c 5 --mem-per-cpu=3G scripts/cluster/pipeline.sbatch --shard K --nshards 4'
  ```
  Finished patients (features JSON with `feat_version` ≥ 2) are skipped automatically, so resubmitting is always safe.
- **Monitor:**
  ```bash
  ssh -o BatchMode=yes $ADA 'squeue -u $USER; ls ~/anchor/data/derived/features | wc -l; ls ~/anchor/data/derived/logs'
  ```
  Logs: `~/anchor/logs/anchor_pipe_<jobid>_*.out`.
- **Generic job templates:** `scripts/cluster/pipeline.sbatch`, `scripts/cluster/smoke.sbatch`, `scripts/cluster/diag.sbatch`, `scripts/cluster/gpu_check.sh`.

## 6. Lessons learned (12 Oct)

| Problem | Fix |
|---|---|
| Two jobs at `-c 10` used the whole CPU quota | Use `-c 5 --mem-per-cpu=3G` |
| A shard OOM-killed at 15 GB on a large bilateral scan | Register images > 10M voxels at 1.5 mm; `gc.collect()` after each patient |
| Partial DICOM left by cancelled jobs was reused by idc-index | Pipeline wipes each batch folder before downloading |
| `sbatch --wrap` installed into `~/.local` with system Python | Use bash script files only |
| `u22-cpu` rejects account `research` | CPU work on `u22` without `--gres` |
| Debug `srun --overlap` on a running GPU job coincided with "CUDA unknown error" | Avoid attaching to running GPU jobs |

## 7. Second account setup (16 Oct 2026)

| Topic | What we found / did |
|---|---|
| **Concurrent jobs** | QoS `medium` allows **4 running jobs per user** (an extra `srun` stays queued while 4 shards run). The account has `research` / `medium` only: no `sub` account. Plan CPU side work on the laptop while a 4-shard run is going |
| **Data restore** | The derived data exist only in the project backup (OneDrive folder `ANCHOR_backup_2026-10-14/`, see HANDOFF_NOTES.md). An "anyone with the link" SharePoint folder can be fetched on the **login node** without rclone: `scripts/cluster/sp_fetch.sh LINK DEST FILE...` (anonymous session cookie + `_layouts/15/download.aspx`, resumable; ≈ 1–1.5 MB/s per connection, so run 2–3 in parallel). Then `bash scripts/cluster/restore_backup.sh` (sha256 vs `MANIFEST.txt`, unpacks into `~/anchor/data` and `~/anchor/models`) |
| **Never two writers on one file** | Restarting a downloader while an old `curl` was still writing corrupted one archive (size larger than the manifest). Kill old processes first, and always verify sha256 |
| **`/share1` file limit** | ≈ 3,000 files per user: keep backups there as tar archives, unpack into `/home2` |
| **Laptop ↔ Ada** | Laptop → Ada upload measured 0.17 MB/s over the VPN: never move bulk data through the laptop |
| **Env build** | `sbatch scripts/cluster/env_build.sbatch` (submit from `~/anchor`) took 32 min on a 1080 Ti node; PyTorch wheels download fast (≈ 12 MB/s), PyPI ≈ 0.5 MB/s. PyRadiomics still fails (not needed) |
| **Job logs** | `#SBATCH --output` paths are now relative (`logs/%x_%j.out`): **always submit from `~/anchor`** |
| **Shards on one node** | Several shards can land on the same node and share its `/scratch`; nnU-Net weights are now unpacked to a private folder and renamed (fixed 16 Oct after two shards crashed) |
| **Array resubmits** | `sbatch --array=1,2 ... ` sets `SLURM_ARRAY_TASK_COUNT=2`; pass `--nshards 4` explicitly so the shards keep their patient lists |
| **Gateway** | Many rapid SSH connections were briefly refused (port 22) on 16 Oct; poll every few minutes, not every few seconds |
| **Gateway resets (18 Oct)** | After a burst of logins the gateway accepts TCP and then resets before the banner (`kex_exchange_identification: read: Connection reset by peer`) for up to about an hour; truncated `scp` / `tar` transfers result. Use **one shared connection**: `ssh -o ControlMaster=auto -o ControlPath=~/.ssh/cm-ada2-%C -o ControlPersist=30m -fN ada2` once, then every `ssh` / `scp` with `-o ControlPath=~/.ssh/cm-ada2-%C` reuses it. Watchers poll through it every 2–15 min. In zsh, `$OPTS` is not word-split: use a bash array (`bash -c 'CM=(...); ssh "${CM[@]}" ...'`) |
| **Ada copy is not a git clone** | `~/anchor` was restored from the backup; push changed scripts with `scp` (one shared connection) |
| **Demo export** | `sbatch scripts/cluster/demo_export.sbatch` re-runs the frozen pipeline with `--demo-stages` into `data/demo_run/<cohort>` (separate `ANCHOR_DERIVED`, frozen data untouched): 9 cases in 11 min |

