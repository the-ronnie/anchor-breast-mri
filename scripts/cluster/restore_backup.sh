#!/bin/bash
# Restore the derived data from the OneDrive backup ANCHOR_backup_2026-10-14/ (see HANDOFF_NOTES.md) into ~/anchor.
# Run on the Ada login node after the archives are in BACKUP (default /share1/$USER/anchor_backup):
#     bash scripts/cluster/restore_backup.sh [BACKUP_DIR]
# Code comes from GitHub (synced to ~/anchor separately); this only fills data/ and models/.
# anchor_small_files.tar is a 14 Oct code snapshot, so only its data/{clinical,locked,mamamia} are taken.
set -euo pipefail
BK=${1:-/share1/$USER/anchor_backup}
A=$HOME/anchor
[ -d "$A/src/anchor" ] || { echo "sync the code to $A first"; exit 1; }

echo "== sha256 (compare with MANIFEST.txt)"
for f in "$BK"/*.tar; do
  h=$(sha256sum "$f" | cut -d' ' -f1)
  if grep -q "$h" "$BK/MANIFEST.txt" 2>/dev/null; then echo "ok        $(basename "$f")"; else echo "NOT IN MANIFEST  $(basename "$f")  $h"; fi
done

FREE_GB=$(df --output=avail -BG "$HOME" | tail -1 | tr -dc 0-9)
[ "$FREE_GB" -ge 12 ] || { echo "only ${FREE_GB} GB free in $HOME (need ~11 GB)"; exit 1; }

restore() {  # archive target_dir
  [ -f "$BK/$1" ] || { echo "missing $1 (skipped)"; return; }
  # Archives either hold the target folder itself (derived/..., derived_ispy1/...) or only its contents.
  local top dest
  top=$(python3 -c "import sys,tarfile;print(tarfile.open(sys.argv[1]).next().name.split('/')[0])" "$BK/$1")
  if [ "$top" = "$(basename "$2")" ]; then dest=$(dirname "$2"); else dest=$2; fi
  mkdir -p "$dest" && tar -C "$dest" -xf "$BK/$1" && echo "restored $1 -> $2"
}
restore anchor_derived_ispy2.tar "$A/data/derived"
restore anchor_derived_ispy1.tar "$A/data/derived_ispy1"
restore anchor_mamamia_share.tar "$A/data/mamamia_share"
restore anchor_models.tar        "$A/models"

if [ -f "$BK/anchor_small_files.tar" ]; then
  tmp=$(mktemp -d)
  tar -C "$tmp" -xf "$BK/anchor_small_files.tar"
  for d in clinical locked mamamia; do
    src=$(find "$tmp" -type d -path "*data/$d" | head -1)
    [ -n "$src" ] && mkdir -p "$A/data/$d" && cp -rn "$src"/. "$A/data/$d"/ && echo "restored data/$d"
  done
  rm -rf "$tmp"
fi

echo "== check (expect 865 / 865 for derived, 121 / 121 for derived_ispy1, 1215 expert masks, 10 model files)"
for d in derived derived_ispy1; do
  echo "$d: features $(find "$A/data/$d/features" -name '*.json' 2>/dev/null | wc -l), crops $(find "$A/data/$d/crops" -name '*.npz' 2>/dev/null | wc -l)"
done
echo "expert masks: $(find "$A/data/mamamia_share" -name '*.nii.gz' 2>/dev/null | wc -l)"
echo "models: $(find "$A/models" -name '*.pt' 2>/dev/null | wc -l)"
ls "$A/data/clinical" "$A/data/locked" "$A/data/mamamia" 2>/dev/null || true
du -sh "$A"; df -h "$HOME" | tail -1
