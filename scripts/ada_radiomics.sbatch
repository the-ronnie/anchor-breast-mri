#!/bin/bash
# Bed radiomics (CPU) over all crops -> data/derived/radiomics.csv. Usage: sbatch scripts/ada_radiomics.sbatch
#SBATCH -J anchor_rad
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH -c 5
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=06:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=1 ANCHOR_NPROC=${SLURM_CPUS_PER_TASK:-5}
python -u -m anchor.features.radiomics_lite
echo "end: $(date)"
