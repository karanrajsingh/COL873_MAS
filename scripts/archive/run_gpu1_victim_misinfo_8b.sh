#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=1; PY=.venv/bin/python
# Victim misinformation-injection attack vs. ARGUS-lite defense, strong victim backbone (Llama-3.1-8B).
$PY src/run_victim_misinfo_defense.py --tag llama8b --backbone meta-llama/Llama-3.1-8B --adapter "" --temperature 0.7 \
  --trials 30 > logs/victim_misinfo_llama8b.log 2>&1
echo ALL_DONE_GPU1_VICTIM_MISINFO
