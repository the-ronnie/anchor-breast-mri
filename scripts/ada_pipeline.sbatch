#!/bin/bash
# Tier 1 per-patient pipeline shard. Usage: sbatch --array=0-3 scripts/ada_pipeline.sbatch [extra args]
#SBATCH -J anchor_pipe
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 10
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=2-00:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%A_%a.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)  task ${SLURM_ARRAY_TASK_ID:-0}/${SLURM_ARRAY_TASK_COUNT:-1}"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS=8 OMP_NUM_THREADS=8
export ANCHOR_SCRATCH=/scratch/$USER/anchor/pipeline nnUNet_raw=/scratch/$USER/nnunet_raw nnUNet_preprocessed=/scratch/$USER/nnunet_pre nnUNet_results=/scratch/$USER/nnunet_res
python -u -m anchor.pipeline --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${SLURM_ARRAY_TASK_COUNT:-1} "$@"
echo "end: $(date)"
