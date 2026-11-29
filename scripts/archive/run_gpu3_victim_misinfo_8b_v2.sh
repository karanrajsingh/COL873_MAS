#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
$PY src/run_victim_misinfo_defense.py --tag llama8b_v2 --backbone meta-llama/Llama-3.1-8B --adapter "" --temperature 0.7 \
  --trials 30 > logs/victim_misinfo_llama8b_v2.log 2>&1
echo ALL_DONE_GPU3_VICTIM_MISINFO_V2
