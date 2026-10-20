#!/bin/bash
# B5 four-visit deep model (one model per job). Submit from ~/anchor: sbatch scripts/cluster/deep_long.sbatch --model anchor_seq
#SBATCH -J anchor_dlong
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 4
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=2-00:00:00
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)  args: $*"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=4 ANCHOR_CACHE=/scratch/$USER/anchor_cache
python -u -m anchor.models.deep_long "$@"
echo "end: $(date)"
