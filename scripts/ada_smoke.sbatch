#!/bin/bash
# Tier 0 smoke tests C2, C6, D1, D2 on 6 training patients (1 GPU).
#SBATCH -J anchor_smoke
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 10
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=03:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export SMOKE_SCRATCH=/scratch/$USER/anchor/smoke nnUNet_raw=/scratch/$USER/nnunet_raw nnUNet_preprocessed=/scratch/$USER/nnunet_pre nnUNet_results=/scratch/$USER/nnunet_res
python -u src/anchor/smoke.py
echo "end: $(date)"
