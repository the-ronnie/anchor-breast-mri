#!/bin/bash
# Generic 1-GPU job in the anchor env (nnU-Net paths set). Usage: sbatch scripts/ada_gpu.sbatch python -m anchor.x args
#SBATCH -J anchor_gpu
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 3
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=12:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)  cmd: $*"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=3 ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS=3
export ANCHOR_SCRATCH=${ANCHOR_SCRATCH:-/scratch/$USER/anchor/pipeline} nnUNet_raw=/scratch/$USER/nnunet_raw nnUNet_preprocessed=/scratch/$USER/nnunet_pre nnUNet_results=/scratch/$USER/nnunet_res
"$@"
echo "end: $(date)"
