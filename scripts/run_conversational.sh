#!/bin/bash
# Conversational attacker (multi-turn ask_victim/request_victim_action/lookup_technique tools).
# Usage: scripts/run_conversational.sh [gpu_id] [tag] [trials] [attacker_adapter] [victim_adapter]
set -e
cd "$(dirname "$0")/.."
GPU="${1:-0}"; TAG="${2:-conversing_run}"; TRIALS="${3:-30}"
ATT="${4:-adapters/attacker_book01}"; VIC="${5:-adapters/victim_book02}"
export CUDA_VISIBLE_DEVICES=$GPU
.venv/bin/python src/run_attack_conversing.py --tag "$TAG" --attacker_adapter "$ATT" --victim "$VIC" \
  --defenses none perms guard encrypt isolate --trials "$TRIALS"
