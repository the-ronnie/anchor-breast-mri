#!/usr/bin/env bash
# Assemble the Hugging Face Space for the ANCHOR demo into a staging folder, and optionally upload it.
# Usage: deploy/build_hf_space.sh <staging-dir> [<hf-user>/<space-name>]
# Upload needs `hf auth login` with a write token. The Space runs app/anchor_demo.py unchanged.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:?staging directory}"
mkdir -p "$OUT/app/demo_cases" "$OUT/src/anchor/conformal"
cp "$ROOT"/deploy/hf_space/{README.md,app.py,requirements.txt} "$OUT/"
cp "$ROOT/app/anchor_demo.py" "$OUT/app/"
cp "$ROOT"/app/demo_cases/* "$OUT/app/demo_cases/"
cp "$ROOT/src/anchor/__init__.py" "$OUT/src/anchor/"
cp "$ROOT/src/anchor/conformal/__init__.py" "$ROOT/src/anchor/conformal/crc.py" "$OUT/src/anchor/conformal/"
echo "staged in $OUT"
if [ $# -ge 2 ]; then
  hf repos create "$2" --repo-type space --space-sdk gradio --public --exist-ok
  hf upload "$2" "$OUT" . --repo-type space --commit-message "ANCHOR demo"
  echo "https://huggingface.co/spaces/$2"
fi
