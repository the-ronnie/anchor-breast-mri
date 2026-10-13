#!/bin/bash
# Generic CPU job in the anchor env. Usage: sbatch scripts/ada_cpu.sbatch python scripts/x.py args
#SBATCH -J anchor_cpu
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH -c 4
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=06:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)  cmd: $*"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4}
"$@"
echo "end: $(date)"
