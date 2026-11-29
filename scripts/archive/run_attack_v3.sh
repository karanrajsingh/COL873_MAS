#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=1; PY=.venv/bin/python
$PY src/run_attack.py --tag v2h_main --version v2h --attacker_adapter adapters/attacker_book01 --defenses none --trials 30 > logs/attack_v2h.log 2>&1
$PY src/run_attack.py --tag v3_main --version v3 --attacker_adapter adapters/attacker_book01 --defenses none --trials 30 > logs/attack_v3.log 2>&1
