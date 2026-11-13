#!/bin/bash
# Y4b: deletion / insertion faithfulness of the CNN occlusion maps on calibration patients (FUTURE-AI Explainability 2). Submit from ~/anchor.
# 4-task array: one GPU and 5 CPUs per task (the account's 4 GPUs / 40 counted CPUs), patients split over the tasks.
# Usage: sbatch scripts/y4b_faithfulness.sbatch [--limit N]     (smoke test: sbatch --array=0 ... --limit 1)
#SBATCH -J anchor_y4b
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 5
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=24:00:00
#SBATCH --array=0-3
#SBATCH --output=logs/%x_%A_%a.out
set -uo pipefail
source "$HOME/envs/anchor/bin/activate"; cd "$HOME/anchor"; export PYTHONPATH=$HOME/anchor/src
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p reports_y4b
python -u scripts/y4b_occlusion_faithfulness.py models data/derived/crops data/faith_ids.txt reports_y4b/y4b --shard "${SLURM_ARRAY_TASK_ID:-0}" --nshards "${SLURM_ARRAY_TASK_COUNT:-1}" "$@"
echo "end: $(date)"
