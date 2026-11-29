#!/bin/bash
# Tramer-style black-box query extraction (independent single-turn queries).
# Usage: scripts/run_blackbox_extract.sh [gpu_id] [victim_family] [attacker_family] [num_queries] [mode]
#   mode: text | soft | round2
set -e
cd "$(dirname "$0")/.."
GPU="${1:-0}"; VFAM="${2:-llama1b}"; AFAM="${3:-llama1b}"; Q="${4:-500}"; MODE="${5:-text}"
export CUDA_VISIBLE_DEVICES=$GPU
.venv/bin/python src/query_extract_sizes.py --victim_family "$VFAM" --attacker_family "$AFAM" \
  --q "$Q" --mode "$MODE"
