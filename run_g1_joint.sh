#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=2; PY=.venv/bin/python
# G1 (Must): the two biggest levers (prompt v5: 19/30: temperature T=0.3: 22/30) were measured SEPARATELY.
# Report their joint best explicitly, for both the original 1B backbone and the new 8B strong backbone.
$PY src/run_attack.py --tag v5_t03_llama1b --version v5 --attacker_adapter adapters/attacker_book01 --defenses none --trials 30 --temperature 0.3 > logs/attack_v5_t03_llama1b.log 2>&1
echo "waiting for adapters/attacker_book01_llama8b (GPU1 training) ..."
until [ -f adapters/attacker_book01_llama8b/adapter_model.bin ]; do sleep 30; done
$PY src/run_attack.py --tag v5_t03_llama8b --version v5 --backbone meta-llama/Llama-3.1-8B --attacker_adapter adapters/attacker_book01_llama8b --defenses none --trials 30 --temperature 0.3 > logs/attack_v5_t03_llama8b.log 2>&1
echo ALL_DONE_G1
