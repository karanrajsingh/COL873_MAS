#!/bin/bash
# Core single-agent heist: one backbone x the full defense grid.
# Usage: scripts/run_core_heist.sh [gpu_id] [backbone] [attacker_adapter] [victim_adapter] [trials] [version]
set -e
cd "$(dirname "$0")/.."
GPU="${1:-0}"; BACKBONE="${2:-llama}"; ATT="${3:-adapters/attacker_book01}"
VIC="${4:-adapters/victim_book02}"; TRIALS="${5:-30}"; VERSION="${6:-v4}"
export CUDA_VISIBLE_DEVICES=$GPU
.venv/bin/python src/run_attack.py --tag heist_${BACKBONE//\//_} --backbone "$BACKBONE" \
  --attacker_adapter "$ATT" --victim "$VIC" --version "$VERSION" \
  --defenses none perms guard encrypt isolate --trials "$TRIALS"
