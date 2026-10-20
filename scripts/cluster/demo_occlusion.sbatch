#!/bin/bash
# Occlusion maps (5 seeds, GPU) for the 9 demo cases; replaces Grad-CAM in the demo (X5b). Submit from ~/anchor.
#SBATCH -J anchor_occl
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 2
#SBATCH --mem-per-cpu=8G
#SBATCH --exclude=gnode022
#SBATCH --time=06:00:00
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
source "$HOME/envs/anchor/bin/activate"; cd "$HOME/anchor"; export PYTHONPATH=$HOME/anchor/src
python -u scripts/x5b_occlusion.py models data/derived/crops 767081 755914 157270 313243 920479 299840
python -u scripts/x5b_occlusion.py models data/derived_ispy1/crops ISPY1_1073
python -u scripts/x5b_occlusion.py models data/derived_nact/crops UCSF-BR-62 UCSF-BR-49
echo "end: $(date)"
