#!/bin/bash
# H1: frozen pipeline with the automatic (nnU-Net T0) tumour-bed prior. Home is nearly full, so features / crops go to
# node-local /scratch; the frozen Siamese scores the crops on the same node; only features (JSON) and scores come home.
# Submit from ~/anchor:  sbatch --array=0-2 scripts/ada/ada_auto_prior.sbatch ispy2   (train + cal, 3 shards)
#                        sbatch scripts/ada/ada_auto_prior.sbatch ispy1 ;  sbatch scripts/ada/ada_auto_prior.sbatch nact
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
T=${SLURM_ARRAY_TASK_ID:-0}; N=${SLURM_ARRAY_TASK_COUNT:-1}
echo "node: $(hostname)  start: $(date)  cohort $COH task $T/$N"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS=8 OMP_NUM_THREADS=8
export ANCHOR_SCRATCH=/scratch/$USER/anchor/auto_$T nnUNet_raw=/scratch/$USER/nnunet_raw nnUNet_preprocessed=/scratch/$USER/nnunet_pre nnUNet_results=/scratch/$USER/nnunet_res
export ANCHOR_DERIVED=/scratch/$USER/auto_out/${COH}_$T
EXTRA=""; [ "$COH" = "ispy2" ] && EXTRA="--splits train,cal"
python -u -m anchor.pipeline --cohort $COH --prior nnunet $EXTRA --shard $T --nshards $N
HOME_OUT=$HOME/anchor/data/auto_$COH
mkdir -p $HOME_OUT/features $HOME_OUT/logs
cp $ANCHOR_DERIVED/features/*.json $HOME_OUT/features/ 2>/dev/null
cp $ANCHOR_DERIVED/logs/* $HOME_OUT/logs/ 2>/dev/null
python -u scripts/score_external_deep.py --crops $ANCHOR_DERIVED/crops --tag auto_${COH}_$T --models anchor
echo "features home: $(ls $HOME_OUT/features | wc -l)  end: $(date)"
