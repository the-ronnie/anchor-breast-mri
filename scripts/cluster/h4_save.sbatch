#!/bin/bash
# Copy the trained H4 nnU-Net (fold "all") from gnode025's node-local scratch to ~/anchor/models/h4 (scratch is purged).
# Submit from ~/anchor after the H4 job ends:  sbatch --nodelist=gnode025 scripts/cluster/h4_save.sbatch
#SBATCH -J anchor_h4save
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH -c 1
#SBATCH --mem=2G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x_%j.out
set -euo pipefail
R=/scratch/$USER/h4/res/Dataset501_ISPY2T3/nnUNetTrainer_250epochs__nnUNetPlans__3d_fullres
D=$HOME/anchor/models/h4; mkdir -p $D/fold_all
cp $R/plans.json $R/dataset.json $R/dataset_fingerprint.json $D/ 2>/dev/null || cp $R/plans.json $R/dataset.json $D/
cp $R/fold_all/checkpoint_final.pth $R/fold_all/progress.png $R/fold_all/training_log_*.txt $D/fold_all/
ls -la $D $D/fold_all; du -sh $D
