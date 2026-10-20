#!/bin/bash
# B4 step 1: list the top two levels of MAMA-MIA on Synapse (no download).
# Token is read by synapseclient from ~/.synapseConfig and is never printed.
# Run: ssh -o BatchMode=yes ada 'bash -l -s' < scripts/cluster/mamamia_list.sh
set -uo pipefail
source /etc/profile.d/modules.sh 2>/dev/null
module load u22/python/3.12.4
[ -d "$HOME/envs/syn" ] || python3 -m venv "$HOME/envs/syn"
source "$HOME/envs/syn/bin/activate"
python -c "import synapseclient" 2>/dev/null || python -m pip install -q synapseclient >/dev/null 2>&1
pkill -u "$USER" -f "synapseutils" 2>/dev/null
python -u - <<'PYEOF'
import synapseclient
syn = synapseclient.Synapse(skip_checks=True)
syn.login(silent=True)
print("logged in as:", syn.getUserProfile()["userName"])

def ls(pid, depth=0, maxdepth=1, limit=12):
    kids = list(syn.getChildren(pid, includeTypes=["folder", "file"]))
    folders = [k for k in kids if k["type"].endswith("Folder")]
    files = [k for k in kids if not k["type"].endswith("Folder")]
    pad = "   " * depth
    print(f"{pad}({len(folders)} folders, {len(files)} files)")
    for f in files[:limit]:
        print(f"{pad} * {f['name']}  {f['id']}")
    for d in folders[:limit]:
        print(f"{pad} - {d['name']}/  {d['id']}")
        if depth < maxdepth:
            ls(d["id"], depth + 1, maxdepth, limit=6)

for pid in ("syn60868042", "syn61247992"):
    ent = syn.get(pid, downloadFile=False)
    print(f"\n### {pid}: {ent.name} ({type(ent).__name__})")
    if type(ent).__name__ in ("Project", "Folder"):
        ls(pid)
PYEOF
