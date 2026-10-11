#!/bin/bash
# Diagnose: GPU from torch, idc-index install, /share1 access from compute nodes.
#SBATCH -J anchor_diag
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 10
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=00:45:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out

set -uo pipefail
echo "node: $(hostname)  start: $(date)  CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-unset}"
nvidia-smi -L
ls -l /dev/nvidia* 2>&1 | head
source "$HOME/envs/anchor/bin/activate"
export PIP_CACHE_DIR=/scratch/$USER/pipcache TMPDIR=/scratch/$USER/tmp
mkdir -p "$PIP_CACHE_DIR" "$TMPDIR"

echo "== torch CUDA"
python - <<'EOF'
import torch
print("torch", torch.__version__, "cuda build", torch.version.cuda)
print("available:", torch.cuda.is_available(), "count:", torch.cuda.device_count())
if torch.cuda.is_available():
    print(torch.cuda.get_device_name(0)); x = torch.randn(1000, 1000, device="cuda"); print("matmul ok", float((x @ x).sum()) != 0)
EOF

echo "== idc-index install (verbose tail)"
python -m pip install idc-index 2>&1 | grep -vE "already satisfied|notice" | tail -25
python -c "import idc_index; print('idc_index', idc_index.__version__)" 2>&1

echo "== /share1 via ssh to login node"
ssh -o BatchMode=yes -o ConnectTimeout=10 ada "ls /share1/$USER/anchor/mamamia | head -3" 2>&1 | head -5

echo "== D3 memory test"
python - <<'EOF'
import time, torch
from monai.networks.nets import resnet18
if not torch.cuda.is_available():
    raise SystemExit("no cuda, skipping D3")
net = resnet18(spatial_dims=3, n_input_channels=3, num_classes=1).cuda()
opt = torch.optim.AdamW(net.parameters(), 1e-4); scaler = torch.amp.GradScaler("cuda")
for bs in (2, 4, 8, 12):
    try:
        torch.cuda.reset_peak_memory_stats(); x = torch.randn(bs, 3, 96, 96, 96, device="cuda"); y = torch.rand(bs, 1, device="cuda")
        t = time.time()
        for _ in range(10):
            with torch.autocast("cuda", dtype=torch.float16):
                loss = torch.nn.functional.binary_cross_entropy_with_logits(net(x), y)
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
        torch.cuda.synchronize()
        print(f"batch {bs}: peak {torch.cuda.max_memory_allocated()/2**30:.2f} GB, {(time.time()-t)/10*1000:.0f} ms/step")
    except RuntimeError as e:
        print(f"batch {bs}: FAILED ({str(e)[:80]})"); break
EOF
echo "end: $(date)"
