#!/bin/bash
# Re-render the 14 failure images (reports/failures) with the corrected titles. CPU only; submit from ~/anchor. Needs the 14 crops unpacked first (see docs/ADA_SETUP.md).
#SBATCH -J anchor_failimg
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH -c 5
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
source "$HOME/envs/anchor/bin/activate"; cd "$HOME/anchor"; export PYTHONPATH=$HOME/anchor/src
python -u scripts/render_failures.py reports/tier4_failures.csv
echo "end: $(date)"
