#!/bin/bash
# Move bulky, re-creatable ANCHOR files from /home2 to /share1 (login node only sees /share1).
# Each archive: tar -> entry count vs find -> sha256 -> MANIFEST line; originals removed only if the count matches.
set -uo pipefail
cd ~/anchor
B=/share1/$USER/anchor_backup_2026-10-20; mkdir -p $B
M=$B/MANIFEST.txt
echo "ANCHOR bulk files moved off /home2 on $(date). Restore: cd ~/anchor && tar xf $B/<archive>" > $M
printf "%-26s %14s %-64s %6s  %s\n" ARCHIVE BYTES SHA256 FILES PATHS >> $M
run() {  # name, paths...
  local n=$1; shift
  local want=$(find "$@" -type f | wc -l)
  nice -n 10 ionice -c3 tar cf $B/$n "$@" || { echo "FAIL tar $n"; return 1; }
  local got=$(tar tf $B/$n | grep -v '/$' | wc -l)
  local sha=$(sha256sum $B/$n | cut -d' ' -f1); local sz=$(stat -c %s $B/$n)
  printf "%-26s %14s %-64s %6s  %s\n" $n $sz $sha $got "$*" >> $M
  if [ "$want" = "$got" ] && [ "$got" -gt 0 ]; then rm -rf "$@"; echo "OK $n: $got files, $(numfmt --to=iec $sz), originals removed"
  else echo "MISMATCH $n: find $want vs tar $got, originals KEPT"; fi
}
run crops_ispy2.tar data/derived/crops
run longcrops_ispy2.tar data/derived/long/crops
run crops_ispy1.tar data/derived_ispy1/crops data/derived_ispy1/long/crops
run crops_nact.tar data/derived_nact/crops data/derived_nact/long/crops
run models_experiments.tar $(ls models/{anchor_ap,anchor_mednet,anchor_seq,anchor_t0t3_64,b5_t3}_seed*.pt)
cat $M; df -h ~ | tail -1; quota -s | tail -1; echo "ARCHIVE DONE $(date)"
