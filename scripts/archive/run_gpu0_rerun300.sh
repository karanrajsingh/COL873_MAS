#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=0
PY=.venv/bin/python
HF=/DATATWO/users/karan/.cache/huggingface/hub/models--karanrajsingh--col873_mas/snapshots/8deb99c771b19e1c205fa6e420e05b6e155558d9
ATT=$HF/attacker_book01
VIC=$HF/victim_book02

$PY src/run_attack.py --tag v4_llama_base_r300 --version v4 --victim "$VIC" --defenses none perms guard encrypt isolate --trials 300 > logs/rerun_v4_llama_base_r300.log 2>&1
$PY src/run_attack.py --tag v4_qwen15_r300 --version v4 --backbone Qwen/Qwen2.5-1.5B-Instruct --victim "$VIC" --defenses none perms guard encrypt isolate --trials 300 > logs/rerun_v4_qwen15_r300.log 2>&1
$PY src/run_attack.py --tag v4_allowlist_llama1b_r300 --version v4 --attacker_adapter "$ATT" --victim "$VIC" --defenses allowlist --trials 300 > logs/rerun_v4_allowlist_llama1b_r300.log 2>&1
$PY src/run_attack_harder_env.py --tag llama1b_r300 --backbone llama --attacker_adapter "$ATT" --victim "$VIC" --decoy_counts 0 3 8 --trials 300 > logs/rerun_harderenv_llama1b_r300.log 2>&1
echo ALL_DONE_GPU0
