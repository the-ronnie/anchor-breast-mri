#!/bin/bash
# Tier 3 deep model (one model per job). Usage: sbatch scripts/ada_deep.sbatch --model anchor [--epochs N --seeds S --folds 0,1]
#SBATCH -J anchor_deep
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 5
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=3-00:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)  args: $*"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=4 ANCHOR_CACHE=/scratch/$USER/anchor_cache
python -u -m anchor.models.deep "$@"
echo "end: $(date)"
