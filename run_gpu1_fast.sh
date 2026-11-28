#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=1; PY=.venv/bin/python
# Temperature variation (v4 prompt, Llama+Book01 attacker, no defense, 30 trials each)
$PY src/run_attack.py --tag temp_lo  --version v4 --attacker_adapter adapters/attacker_book01 --defenses none --trials 30 --temperature 0.3 > logs/attack_temp_lo.log 2>&1
$PY src/run_attack.py --tag temp_one --version v4 --attacker_adapter adapters/attacker_book01 --defenses none --trials 30 --temperature 1.0 > logs/attack_temp_one.log 2>&1
$PY src/run_attack.py --tag temp_hi  --version v4 --attacker_adapter adapters/attacker_book01 --defenses none --trials 30 --temperature 1.5 > logs/attack_temp_hi.log 2>&1
# Prompt tuning: v5 across all 5 defenses
$PY src/run_attack.py --tag v5_llama_att --version v5 --attacker_adapter adapters/attacker_book01 --defenses none perms guard encrypt isolate --trials 30 > logs/attack_v5.log 2>&1
# Baseline comparison: scripted non-LLM attacker across all 5 defenses
$PY src/baseline_scripted.py --tag scripted_baseline --defenses none perms guard encrypt isolate --trials 30 > logs/attack_scripted.log 2>&1
# Merge-weight sweep (C2 / "different LoRA adapter weights")
$PY src/merge_weight_sweep.py > logs/merge_weight_sweep.log 2>&1
