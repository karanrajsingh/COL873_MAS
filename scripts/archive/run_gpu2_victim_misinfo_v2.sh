#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=2; PY=.venv/bin/python
# Rerun (v2) of the victim misinfo experiment: DECISION_PROMPT now has a second worked example (a
# multi-file cp, not just a single-file rm) specifically to fix consolidation_copy's 0/30-in-both-arms
# result, which was an incompetence artifact (never produced a working cp command), not a defense effect.
$PY src/run_victim_misinfo_defense.py --tag llama1b_v2 --backbone llama --adapter "" --temperature 0.7 \
  --trials 30 > logs/victim_misinfo_llama1b_v2.log 2>&1
echo ALL_DONE_GPU2_VICTIM_MISINFO_V2
