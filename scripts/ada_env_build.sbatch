#!/bin/bash
# Tier 0 A5 + D3: build the project venv in $HOME and test GPU memory for the 3D model.
#SBATCH -J anchor_env2
#SBATCH -A research
#SBATCH --qos=medium
#SBATCH -p u22
#SBATCH --gres=gpu:1
#SBATCH -c 10
#SBATCH --mem-per-cpu=3G
#SBATCH --exclude=gnode022
#SBATCH --time=01:00:00
#SBATCH --output=/home2/rohan.agarwal/anchor/logs/%x_%j.out

set -uo pipefail
echo "node: $(hostname)  start: $(date)"
source /etc/profile.d/modules.sh 2>/dev/null
module load u22/python/3.12.4
export PIP_CACHE_DIR=/scratch/$USER/pipcache TMPDIR=/scratch/$USER/tmp
mkdir -p "$PIP_CACHE_DIR" "$TMPDIR"

ENV=$HOME/envs/anchor
[ -d "$ENV" ] || python3 -m venv "$ENV"
source "$ENV/bin/activate"
python -m pip install -q --upgrade pip wheel
python -c "import torch" 2>/dev/null || python -m pip install -q torch torchvision --index-url https://download.pytorch.org/whl/cu126 || echo "TORCH INSTALL FAILED"
for pkg in monai nnunetv2 antspyx SimpleITK highdicom idc-index nibabel dcm2niix pydicom \
           scikit-learn statsmodels mapie pandas openpyxl matplotlib pytest; do
  timeout 900 python -m pip install -q "$pkg" >/dev/null 2>&1 && echo "ok   $pkg" || echo "FAIL $pkg"
done
# pyradiomics has no cp312 wheel; try once with a cap, defer if it fails (needed only for Tier 1 B3)
timeout 900 python -m pip install -q pyradiomics >/dev/null 2>&1 && echo "ok   pyradiomics" || echo "FAIL pyradiomics (deferred)"

echo "== versions"
python - <<'EOF'
import importlib
for m in ["torch","monai","nnunetv2","ants","SimpleITK","radiomics","highdicom","idc_index","nibabel","sklearn","statsmodels","mapie"]:
    try:
        mod = importlib.import_module(m); print(f"{m:12s} {getattr(mod,'__version__','?')}")
    except Exception as e:
        print(f"{m:12s} IMPORT FAILED: {type(e).__name__}: {e}")
EOF
which dcm2niix && dcm2niix -v 2>&1 | head -1

echo "== D3: 3D ResNet-18, 3 channels, 96^3, fp16 AMP"
python - <<'EOF'
import time, torch
from monai.networks.nets import resnet18
print("cuda:", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
dev = "cuda"
net = resnet18(spatial_dims=3, n_input_channels=3, num_classes=1).to(dev)
opt = torch.optim.AdamW(net.parameters(), 1e-4)
scaler = torch.amp.GradScaler("cuda")
for bs in (2, 4, 8):
    try:
        torch.cuda.reset_peak_memory_stats(); x = torch.randn(bs, 3, 96, 96, 96, device=dev); yb = torch.rand(bs, 1, device=dev)
        t = time.time()
        for _ in range(10):
            with torch.autocast("cuda", dtype=torch.float16):
                loss = torch.nn.functional.binary_cross_entropy_with_logits(net(x), yb)
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
        torch.cuda.synchronize()
        print(f"batch {bs}: peak {torch.cuda.max_memory_allocated()/2**30:.2f} GB, {(time.time()-t)/10*1000:.0f} ms/step")
    except RuntimeError as e:
        print(f"batch {bs}: FAILED ({str(e)[:80]})"); break
EOF

echo "== A: /share1 visible from compute node?"
ls -d /share1/$USER && touch /share1/$USER/.anchor_write_test && echo "share1 writable from $(hostname)" && rm /share1/$USER/.anchor_write_test
du -sh "$ENV"; df -h $HOME | tail -1
echo "end: $(date)"
