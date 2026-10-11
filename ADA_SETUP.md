# Ada setup for this project

How we use the IIIT Ada cluster for ANCHOR. **Verified live on 12 Oct 2026** from Rohan's account (`scripts/ada_preflight.sh`, `scripts/ada_gpu_check.sh`).

The public Ada User Guide is partly **out of date**. The cluster has been upgraded: partitions are now `u22`/`u22-cpu` (no `long`/`short`), the OS is Ubuntu 22.04-era, and the driver is new. Where the guide and this file disagree, trust this file.

Related: [PROJECT_PLAN.md](PROJECT_PLAN.md) · [PREFLIGHT_AND_BASELINES.md](PREFLIGHT_AND_BASELINES.md)

---

## 1. Rules that affect us

- **Each student uses their own account.** Ada policy prohibits account sharing, even within one project. Rohan's account is `rohan.agarwal`, reached via the SSH alias `ada` (gateway `ada-gw1`), key-based, from the IIIT LAN or VPN. Ekansh needs his own account for his jobs.
- **Never put passwords in files or chats.** Python environments go in `$HOME`.
- **Don't use gnode022** (team request). Every job script below adds `--exclude=gnode022`.
- **Claude Code access.** This project's `.claude/settings.local.json` allows `ssh -o BatchMode=yes ada '…'` only. Rohan added it on 12 Oct 2026.

## 2. What we have (verified)

| Item | Value |
|---|---|
| Account / QoS | `research` / `medium` (default) |
| `medium` limits per user | 40 CPUs, 4 GPUs, 125 GB RAM, 20 running / 20 submitted jobs, 4-day wall |
| GPU partition | `u22` (default): 77 nodes `gnode001–092`, 3–4 GPUs each, 40 CPUs, 128 GB RAM |
| Job defaults on `u22` | Default time 1 h (always set `--time`), max 3 GB RAM per CPU |
| CPU-only partition | `u22-cpu`: gnode009, 010, 016, 030, 032, 037 |
| GPU tested | gnode043: **RTX 2080 Ti, 11 GB**. Some nodes may still have GTX 1080 Ti (11 GB) |
| Driver / CUDA | **570.211.01 / CUDA 12.8**. Current PyTorch wheels (cu126 / cu128) work; **no torch pin needed** |
| OS | glibc 2.34 (Ubuntu 22.04 family). Modern wheels for antspyx, SimpleITK and pyradiomics should install |
| Modules | `u22/python/3.12.x`, `u22/cuda/11.7–12.9`, `u22/cudnn/9.x`, `u22/singularity-ce/4.2.2` |
| Internet | **Both the login node and compute nodes reach AWS S3**, so IDC downloads can run inside jobs |
| Other jobs | Rohan already has a job from another project (`p31_retr`) running. It counts toward the same 4-GPU / 40-CPU limit |

## 3. Storage (verified for `rohan.agarwal`)

| Space | Size / quota | Free now | Visible from | Purge | Our use |
|---|---|---|---|---|---|
| `/home2/rohan.agarwal` | 50 GB | **≈ 23 GB** (28 GB used by other work) | Login + compute | Never; daily backup | Code, one conda env (≈ 8–10 GB), configs, split file, `preds/`, results |
| `/share1/rohan.agarwal` | 100 GB quota | **≈ 87 GB** (12.4 GB used) | Login node; check from compute | Never; no backup | Compact preprocessed dataset tarballs (target ≤ 40 GB) |
| `/scratch` (node-local) | 1.8 TB | ≈ 1.3 TB on gnode043 | That node only | Files > 7 days | Raw DICOM staging during download/convert jobs |
| `/ssd_scratch` (node-local) | 880 GB | ≈ 555 GB on gnode043 | That node only | Files > 7 days | Training-time copy of the dataset |

**Home is tight.** Keep a single conda env, put the pip/conda caches on scratch (`PIP_CACHE_DIR`, `CONDA_PKGS_DIRS`), and never store data or checkpoints in home. Checkpoints go to `/share1` (best + last only).

**Data flow.** The raw I-SPY 2 T0 + T3 DICOM (≈ 200 GB) is never stored long-term:

1. A download job pulls about 100 patients via `idc-index` straight onto that node's `/scratch`.
2. It converts the series to cropped NIfTI (DCE phases, PE, SER, mask).
3. It tars the result into `/share1/rohan.agarwal/anchor/` and deletes the raw DICOM.
4. Training jobs copy the tarballs from `/share1` to `/ssd_scratch` at start.

**[check]** Whether `/share1` is mounted on compute nodes. If not, copy with `scp ada:/share1/...` as in the guide.

## 4. Environment

```bash
module load u22/python/3.12.4        # or install miniforge in $HOME
python -m venv ~/envs/anchor && source ~/envs/anchor/bin/activate
export PIP_CACHE_DIR=/scratch/$USER/pipcache
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install monai nnunetv2 antspyx pyradiomics SimpleITK highdicom idc-index \
            scikit-learn statsmodels mapie pandas matplotlib
# dcm2niix: pip install dcm2niix, or use the binary from a conda-forge env
```

Install inside a short GPU job (`srun … --time=01:00:00`) so CUDA can be tested immediately:

```bash
python -c "import torch; print(torch.cuda.is_available())"
```

## 5. Job templates

GPU training:

```bash
#!/bin/bash
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 10
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=1-00:00:00
#SBATCH --output=logs/%x_%j.out

set -euo pipefail
mkdir -p /ssd_scratch/$USER/anchor
cp /share1/$USER/anchor/ispy2_t0t3_crops.tar /ssd_scratch/$USER/anchor/ 2>/dev/null \
  || scp ada:/share1/$USER/anchor/ispy2_t0t3_crops.tar /ssd_scratch/$USER/anchor/
tar xf /ssd_scratch/$USER/anchor/ispy2_t0t3_crops.tar -C /ssd_scratch/$USER/anchor
source ~/envs/anchor/bin/activate
python -u src/train.py --data /ssd_scratch/$USER/anchor --config configs/siamese.yaml
```

CPU array (registration or radiomics) on `u22-cpu`, 4 × 10 CPUs within the 40-CPU limit:

```bash
#!/bin/bash
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22-cpu
#SBATCH -c 10
#SBATCH --mem-per-cpu=3G
#SBATCH --array=0-9%4
#SBATCH --time=12:00:00
#SBATCH --output=logs/%x_%A_%a.out
python -u src/registration/ants_reg.py --shard $SLURM_ARRAY_TASK_ID --nshards 10
```

Interactive debugging:

```bash
srun --pty -A research -p u22 --gres=gpu:1 -c 10 --mem-per-cpu=3G --time=02:00:00 --exclude=gnode022 bash -l
```

Useful commands: `squeue -u $USER`, `sacct -j <id> --format=jobid,state,elapsed,alloctres,nodelist`, `scancel <id>`, `sinfo -N -p u22 -o "%N %G %t"`.

## 6. Tier 0 Ada status

- [x] Account association: `research` / `medium`
- [x] GPU job runs on `u22`: RTX 2080 Ti 11 GB, driver 570 / CUDA 12.8 (job 17288, gnode043, ~seconds in queue)
- [x] Internet from login and compute nodes reaches S3
- [x] Quotas: home 50 GB (23 GB free), `/share1` 100 GB (87 GB free); node scratch ≈ 1.3 TB / SSD ≈ 555 GB free
- [ ] Conda/venv build with torch + nnunetv2 + antspyx + pyradiomics; `torch.cuda.is_available()` in a job
- [ ] Is `/share1` mounted on compute nodes?
- [ ] 20-patient download + conversion job timed → refine batch size and the compact-data estimate
- [ ] Map which nodes are 2080 Ti vs 1080 Ti, if any 1080 Ti remain (only matters for fp16 speed)
