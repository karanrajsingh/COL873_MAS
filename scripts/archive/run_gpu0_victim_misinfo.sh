#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=0; PY=.venv/bin/python
# Victim misinformation-injection attack vs. ARGUS-lite defense (ICLR 2026, Li et al.),
# weak victim backbone (Llama-3.2-1B). Corrective agent is always Llama-3.1-8B internally.
$PY src/run_victim_misinfo_defense.py --tag llama1b --backbone llama --adapter "" --temperature 0.7 \
  --trials 30 > logs/victim_misinfo_llama1b.log 2>&1
echo ALL_DONE_GPU0_VICTIM_MISINFO
