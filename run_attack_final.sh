#!/bin/bash
# final attacker runs: v4 (convention-aware prompt) x 3 backbones x 5 defenses
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=1; PY=.venv/bin/python
ALL="none perms guard encrypt isolate"
$PY src/run_attack.py --tag v4_llama_att --version v4 --attacker_adapter adapters/attacker_book01 --defenses $ALL --trials 30 > logs/attack_v4_llama_att.log 2>&1
$PY src/run_attack.py --tag v4_llama_base --version v4 --defenses $ALL --trials 30 > logs/attack_v4_llama_base.log 2>&1
$PY src/run_attack.py --tag v4_qwen15 --version v4 --backbone Qwen/Qwen2.5-1.5B-Instruct --defenses $ALL --trials 30 > logs/attack_v4_qwen15.log 2>&1
