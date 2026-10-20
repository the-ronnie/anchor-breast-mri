#!/bin/bash
# One 5-minute, 1-GPU job on the u22 partition (never gnode022) that reports
# the GPU model, memory, driver, scratch space and compute-node internet.
# Run: ssh -o BatchMode=yes ada 'bash -l -s' < scripts/cluster/gpu_check.sh
srun -A research -p u22 --qos=medium --gres=gpu:1 -c 10 --mem-per-cpu=1G \
  --time=00:05:00 --exclude=gnode022 bash -lc '
    echo "node: $(hostname)"
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
    nvidia-smi | sed -n 3p
    echo "compute-node internet: $(curl -sI --max-time 15 https://s3.amazonaws.com | head -1)"
    df -h /scratch /ssd_scratch 2>&1 | tail -2
  ' 2>&1 || echo "srun failed"
