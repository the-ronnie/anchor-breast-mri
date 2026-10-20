#!/bin/bash
# Ada pre-flight checks for runbook A1-A5 (see docs/ADA_SETUP.md section 7).
# Read-only: prints facts, creates no files. The only resource it uses is one
# 5-minute, 1-GPU srun job on the u22 partition, never gnode022.
#
# Run from your laptop (IIIT LAN or VPN):
#   ssh rohan.agarwal@ada-gw1 'bash -l -s' < scripts/cluster/preflight.sh | tee ada_preflight.log
# Then share ada_preflight.log (it contains no secrets).

set -u
[ -f /etc/profile.d/modules.sh ] && source /etc/profile.d/modules.sh

sec() { echo; echo "===== $* ====="; }

sec "identity";            whoami; hostname; date; echo "HOME=$HOME"
sec "slurm associations";  sacctmgr -nP show assoc user="$USER" format=Account,QOS,DefaultQOS 2>&1
sec "qos limits";          sacctmgr -nP show qos format=Name,MaxWall,MaxTRESPerUser,MaxJobsPerUser,MaxSubmitJobsPerUser 2>&1 | head -20
sec "partitions";          sinfo -o "%P %a %l %D %G" 2>&1
sec "u22 node states";    sinfo -N -p u22 -o "%N %G %t" 2>&1 | sort -u | head -90
sec "my jobs";             squeue -u "$USER" 2>&1
sec "quotas";              quota -s 2>&1 | head -20
sec "disk";                df -h "$HOME" /share1/"$USER" 2>&1
sec "share1 datasets";     ls /share1/dataset 2>&1 | head -30
sec "login-node internet"; curl -sI --max-time 15 https://s3.amazonaws.com 2>&1 | head -1 || echo "no response"
sec "glibc (login)";       ldd --version 2>&1 | head -1
sec "modules";             module avail 2>&1 | tr -s ' ' '\n' | grep -iE "python|cuda|cudnn|singularity" | sort -u

sec "GPU job: 1 GPU on u22, 5 min, excluding gnode022"
timeout 900 srun -A research -p u22 --qos=medium --gres=gpu:1 -c 10 --mem-per-cpu=1G \
  --time=00:05:00 --exclude=gnode022 bash -lc '
    echo "node: $(hostname)"
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
    echo "compute-node internet: $(curl -sI --max-time 15 https://s3.amazonaws.com 2>&1 | head -1)"
    df -h /scratch /ssd_scratch 2>&1 | tail -2
    echo "glibc: $(ldd --version 2>&1 | head -1)"
  ' 2>&1 || echo "srun failed or timed out after 15 min of queueing (see message above)"

sec "done"
