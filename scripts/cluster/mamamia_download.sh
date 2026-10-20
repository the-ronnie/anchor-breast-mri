#!/bin/bash
# B4 step 2: download the MAMA-MIA parts we need into /share1 (I-SPY cases only).
# Runs detached with nohup on the login node; log: ~/anchor/logs/mamamia_dl.log
# Run: ssh -o BatchMode=yes ada 'bash -l -s' < scripts/cluster/mamamia_download.sh
set -uo pipefail
DEST=/share1/$USER/anchor/mamamia
mkdir -p "$DEST" "$HOME/anchor/logs"
cat > "$HOME/anchor/scripts_mamamia_dl.py" <<'PYEOF'
import os, sys, time, synapseclient
DEST = sys.argv[1]
syn = synapseclient.Synapse(skip_checks=True); syn.login(silent=True)
t0 = time.time()
def get(eid, sub=""):
    d = os.path.join(DEST, sub); os.makedirs(d, exist_ok=True)
    syn.get(eid, downloadLocation=d, ifcollision="keep.local")
for eid in ("syn64854989", "syn60880777", "syn61338741"):          # info xlsx, splits, QC scores
    get(eid); print("ok", eid, flush=True)
get("syn61906708", "nnunet_weights"); print("ok nnU-Net weights", flush=True)
def isp(name): return name.upper().startswith(("ISPY1", "ISPY2", "NACT"))
for folder, sub in (("syn64871175", "segmentations_expert"), ("syn64889927", "patient_info_files")):
    kids = [k for k in syn.getChildren(folder) if isp(k["name"])]
    print(f"{sub}: {len(kids)} I-SPY/NACT entries", flush=True)
    for i, k in enumerate(kids):
        if k["type"].endswith("Folder"):
            for kk in syn.getChildren(k["id"]):
                get(kk["id"], os.path.join(sub, k["name"]))
        else:
            get(k["id"], sub)
        if i % 100 == 0:
            print(f"  {sub}: {i}/{len(kids)}  {time.time()-t0:.0f}s", flush=True)
print(f"DONE in {time.time()-t0:.0f}s", flush=True)
PYEOF
source /etc/profile.d/modules.sh 2>/dev/null
module load u22/python/3.12.4
source "$HOME/envs/syn/bin/activate"
nohup python -u "$HOME/anchor/scripts_mamamia_dl.py" "$DEST" > "$HOME/anchor/logs/mamamia_dl.log" 2>&1 &
echo "started pid $!  -> $DEST"
