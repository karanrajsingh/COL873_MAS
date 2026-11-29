#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=2; PY=.venv/bin/python
# E2b (Must-adjacent): does the semantic path-allowlist defense close the find -exec guard bypass (5.8)?
# v4 prompt (the prompt version that found the bypass), 30 trials, meta-llama backbones only.
$PY src/run_attack.py --tag v4_allowlist_llama1b --version v4 --attacker_adapter adapters/attacker_book01 --defenses allowlist --trials 30 > logs/attack_v4_allowlist_llama1b.log 2>&1
until [ -f adapters/attacker_book01_llama8b/adapter_model.bin ]; do sleep 20; done
$PY src/run_attack.py --tag v4_allowlist_llama8b --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter adapters/attacker_book01_llama8b --defenses allowlist --trials 30 > logs/attack_v4_allowlist_llama8b.log 2>&1
echo ALL_DONE_E2B
