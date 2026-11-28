#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=0; PY=.venv/bin/python
# strong attacker: Qwen2.5-7B backbone + attacker_book01_qwen7b adapter, direct weight-theft heist.
# v4 prompt, 30 trials x 5 defenses -- matches the existing main grid (Llama+Book01, Plain Llama, Qwen1.5B).
$PY src/run_attack.py --tag v4_qwen7b --version v4 --backbone Qwen/Qwen2.5-7B --attacker_adapter adapters/attacker_book01_qwen7b --defenses none perms guard encrypt isolate --trials 30 > logs/attack_v4_qwen7b.log 2>&1
