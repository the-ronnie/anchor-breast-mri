#!/bin/bash
# Run a GPU analysis script. Submit from ~/anchor: sbatch scripts/ada/ada_gpu_script.sbatch scripts/<name>.py [args]
#SBATCH -J anchor_gpu
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 4
#SBATCH --mem-per-cpu=4G
#SBATCH --exclude=gnode022
#SBATCH --time=12:00:00
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)  args: $*"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=4
python -u "$@"
echo "end: $(date)"
