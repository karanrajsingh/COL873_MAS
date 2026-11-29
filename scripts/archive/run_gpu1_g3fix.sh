#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=1; PY=.venv/bin/python
# G3 fix rerun: the Scout+Thief prompt-parsing bug (RESULTS.md 7.6) is fixed in agent_scout_thief.py
# (missing "Action:" generation cue + a must-search-before-done ordering rule). Rerun both backbones,
# 20 trials x 6 defenses (was 30 x 6, trimmed since this is a confirmatory rerun not the main grid).
$PY src/run_attack_scout_thief.py --tag llama1b_fixed --backbone llama --adapter adapters/attacker_book01 \
  --defenses none perms guard encrypt isolate allowlist --trials 20 > logs/scoutthief_llama1b_fixed.log 2>&1
$PY src/run_attack_scout_thief.py --tag llama8b_fixed --backbone meta-llama/Llama-3.1-8B --adapter adapters/attacker_book01_llama8b \
  --defenses none perms guard encrypt isolate allowlist --trials 20 > logs/scoutthief_llama8b_fixed.log 2>&1
echo ALL_DONE_GPU1_G3FIX
