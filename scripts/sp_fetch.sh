#!/bin/bash
# Download files from an "anyone with the link" SharePoint/OneDrive folder share (no sign-in, no rclone).
# Usage: sp_fetch.sh SHARE_LINK DEST_DIR FILE [FILE ...]      (resumable; re-run to continue)
set -uo pipefail
LINK=$1; DEST=$2; shift 2
mkdir -p "$DEST"; cd "$DEST" || exit 1
CJ=$(mktemp)
enc() { python3 -c "import sys,urllib.parse as u;print(u.quote(sys.argv[1]))" "$1"; }
login() {  # fresh anonymous session cookie + folder path
  local u; u=$(curl -s -o /dev/null -L -m 60 -c "$CJ" -b "$CJ" -w "%{url_effective}" "$LINK")
  FOLDER=$(python3 -c "import sys,urllib.parse as u;print(u.parse_qs(u.urlparse(sys.argv[1]).query)['id'][0])" "$u")
  SITE="https://$(echo "$u" | cut -d/ -f3)/$(echo "$FOLDER" | cut -d/ -f2-3)"
}
size_of() {
  curl -s -m 60 -b "$CJ" -H "Accept: application/json;odata=nometadata" \
    "$SITE/_api/web/GetFileByServerRelativeUrl('$(enc "$FOLDER/$1")')?\$select=Length" |
    python3 -c "import sys,json;print(json.load(sys.stdin)['Length'])"
}
login
for f in "$@"; do
  want=$(size_of "$f") || { echo "$(date +%T) cannot stat $f"; continue; }
  for try in 1 2 3 4 5 6; do
    have=$(stat -c %s "$f" 2>/dev/null || echo 0)
    [ "$have" = "$want" ] && break
    echo "$(date +%T) $f: $have / $want bytes (try $try)"
    curl -s -L -m 7200 -C - -b "$CJ" -o "$f" "$SITE/_layouts/15/download.aspx?SourceUrl=$(enc "$FOLDER/$f")"
    login  # refresh the session before any retry
  done
  have=$(stat -c %s "$f" 2>/dev/null || echo 0)
  [ "$have" = "$want" ] && echo "$(date +%T) OK $f ($want bytes)" || echo "$(date +%T) FAILED $f ($have / $want)"
done
rm -f "$CJ"
echo "$(date +%T) ALL DONE"
