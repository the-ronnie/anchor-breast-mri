#!/bin/bash
# H1: frozen pipeline with the automatic (nnU-Net T0) tumour-bed prior into a separate folder (frozen data untouched).
# Submit from ~/anchor:  sbatch --array=0-2 scripts/ada_auto_prior.sbatch ispy2   (train + cal, 3 shards)
#                        sbatch scripts/ada_auto_prior.sbatch ispy1 ; sbatch scripts/ada_auto_prior.sbatch nact
#SBATCH -J anchor_auto
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=3-00:00:00
#SBATCH --output=logs/%x_%A_%a.out
set -uo pipefail
COH=${1:-ispy2}
echo "node: $(hostname)  start: $(date)  cohort $COH task ${SLURM_ARRAY_TASK_ID:-0}/${SLURM_ARRAY_TASK_COUNT:-1}"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS=8 OMP_NUM_THREADS=8
export ANCHOR_SCRATCH=/scratch/$USER/anchor/auto nnUNet_raw=/scratch/$USER/nnunet_raw nnUNet_preprocessed=/scratch/$USER/nnunet_pre nnUNet_results=/scratch/$USER/nnunet_res
export ANCHOR_DERIVED=$HOME/anchor/data/auto_$COH
EXTRA=""; [ "$COH" = "ispy2" ] && EXTRA="--splits train,cal"
python -u -m anchor.pipeline --cohort $COH --prior nnunet $EXTRA --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${SLURM_ARRAY_TASK_COUNT:-1}
echo "end: $(date)"
