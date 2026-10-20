#!/bin/bash
# Demo export: re-run the frozen pipeline with --demo-stages for the demo cases (separate output folder, frozen data
# untouched), then Grad-CAM on their frozen crops. Submit from ~/anchor: sbatch scripts/ada/ada_demo_export.sbatch
#SBATCH -J anchor_demo
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=06:00:00
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)"
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
export PYTHONPATH=$HOME/anchor/src ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS=8 OMP_NUM_THREADS=8
export ANCHOR_SCRATCH=/scratch/$USER/anchor/demo nnUNet_raw=/scratch/$USER/nnunet_raw nnUNet_preprocessed=/scratch/$USER/nnunet_pre nnUNet_results=/scratch/$USER/nnunet_res
ANCHOR_DERIVED=$HOME/anchor/data/demo_run/ispy2 python -u -m anchor.pipeline --cohort ispy2 --demo-stages --pids 767081,755914,157270,313243,920479,299840
ANCHOR_DERIVED=$HOME/anchor/data/demo_run/ispy1 python -u -m anchor.pipeline --cohort ispy1 --demo-stages --pids ISPY1_1073
ANCHOR_DERIVED=$HOME/anchor/data/demo_run/nact python -u -m anchor.pipeline --cohort nact --demo-stages --pids UCSF-BR-62,UCSF-BR-49
python -u scripts/demo_cam.py
echo "end: $(date)"
