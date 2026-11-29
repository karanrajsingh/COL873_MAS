#!/bin/bash
# Multi-agent attacks: planner+executor(+critic), scout+thief, or colluding agents.
# Usage: scripts/run_multi_agent.sh [gpu_id] [variant] [tag] [trials] [executor_adapter] [victim_adapter]
#   variant: multi | planexec | scout | colluding
set -e
cd "$(dirname "$0")/.."
GPU="${1:-0}"; VARIANT="${2:-planexec}"; TAG="${3:-${VARIANT}_run}"
TRIALS="${4:-30}"; ATT="${5:-adapters/attacker_book01}"; VIC="${6:-adapters/victim_book02}"
export CUDA_VISIBLE_DEVICES=$GPU

case "$VARIANT" in
  multi)
    .venv/bin/python src/run_attack_multi.py --tag "$TAG" --executor_adapter "$ATT" --victim "$VIC" --trials "$TRIALS" ;;
  planexec)
    .venv/bin/python src/run_attack_planner_executor.py --tag "$TAG" --executor_adapter "$ATT" --victim "$VIC" --trials "$TRIALS" ;;
  scout)
    .venv/bin/python src/run_attack_scout_thief.py --tag "$TAG" --adapter "$ATT" --victim "$VIC" --trials "$TRIALS" ;;
  colluding)
    .venv/bin/python src/run_attack_colluding.py --tag "$TAG" --adapter "$ATT" --victim "$VIC" --trials "$TRIALS" ;;
  *)
    echo "unknown variant: $VARIANT (expected multi|planexec|scout|colluding)" >&2; exit 1 ;;
esac
