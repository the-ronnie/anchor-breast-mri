#!/bin/bash
# H4: train nnU-Net on I-SPY 2 train T3 scans (label = trial T3 FTV), predict cal; all on node-local /scratch.
# Submit from ~/anchor:  sbatch scripts/cluster/h4.sbatch  (add --nodelist=<node> to reuse that node's scratch export)
#SBATCH -J anchor_h4
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem-per-cpu=4G
#SBATCH --exclude=gnode022
#SBATCH --time=3-00:00:00
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
echo "node: $(hostname)  start: $(date)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
source "$HOME/envs/anchor/bin/activate"
cd "$HOME/anchor"
W=/scratch/$USER/h4
export PYTHONPATH=$HOME/anchor/src OMP_NUM_THREADS=8 ANCHOR_SCRATCH=$W
export nnUNet_raw=$W/raw nnUNet_preprocessed=$W/pre nnUNet_results=$W/res H4_PRED=$W/pred_cal
export nnUNet_compile=f  # torch.compile / Triton does not support the GTX 1080 Ti (compute capability 6.1)
mkdir -p $W
[ -f $nnUNet_raw/Dataset501_ISPY2T3/dataset.json ] || python -u scripts/h4_t3_segmenter.py export
echo "export done: $(ls $nnUNet_raw/Dataset501_ISPY2T3/imagesTr | wc -l) train, $(ls $nnUNet_raw/Dataset501_ISPY2T3/imagesTs | wc -l) cal  $(date)"
[ -d $nnUNet_preprocessed/Dataset501_ISPY2T3/nnUNetPlans_3d_fullres ] || nnUNetv2_plan_and_preprocess -d 501 -c 3d_fullres -np 6 --verify_dataset_integrity
echo "preprocess done $(date)"
nnUNetv2_train 501 3d_fullres all -tr nnUNetTrainer_250epochs
echo "train done $(date)"
nnUNetv2_predict -i $nnUNet_raw/Dataset501_ISPY2T3/imagesTs -o $H4_PRED -d 501 -c 3d_fullres -f all -tr nnUNetTrainer_250epochs
python -u scripts/h4_t3_segmenter.py evaluate
mkdir -p $HOME/anchor/data/h4 && cp $W/res/Dataset501_ISPY2T3/nnUNetTrainer_250epochs__nnUNetPlans__3d_fullres/fold_all/progress.png $HOME/anchor/data/h4/ 2>/dev/null
echo "end: $(date)"
