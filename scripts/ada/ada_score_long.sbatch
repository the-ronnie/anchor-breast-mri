#!/bin/bash
# Score four-visit crops with saved B5 weights. Submit from ~/anchor: sbatch scripts/ada/ada_score_long.sbatch --crops ... [--tag ...|--check]
#SBATCH -J anchor_slong
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 4
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=04:00:00
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)  args: $*"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=4
python -u scripts/score_external_long.py "$@"
echo "end: $(date)"
