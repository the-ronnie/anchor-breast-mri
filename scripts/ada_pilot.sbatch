#!/bin/bash
# Tier 0 B2 + C1-C3: 20-patient T0/T3 pilot download and DICOM inspection (CPU only).
#SBATCH -J anchor_pilot
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH -c 8
#SBATCH --exclude=gnode022
#SBATCH --mem-per-cpu=3G
#SBATCH --time=02:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out

set -uo pipefail
echo "node: $(hostname)  start: $(date)"
source "${ANCHOR_ENV:-$HOME/envs/anchor}/bin/activate"
cd "$HOME/anchor"
export PILOT_SCRATCH=/scratch/$USER/anchor/pilot
python -u src/anchor/io/pilot.py
echo "== scratch usage"; du -sh /scratch/$USER/anchor/pilot 2>/dev/null
echo "end: $(date)"
