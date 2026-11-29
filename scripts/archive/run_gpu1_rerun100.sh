#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=1
PY=.venv/bin/python
HF=/DATATWO/users/karan/.cache/huggingface/hub/models--karanrajsingh--col873_mas/snapshots/8deb99c771b19e1c205fa6e420e05b6e155558d9
ATT=$HF/attacker_book01
VIC=$HF/victim_book02

$PY src/run_attack.py --tag v3_main_r100 --version v3 --attacker_adapter "$ATT" --victim "$VIC" --defenses none --trials 100 > logs/rerun_v3_r100.log 2>&1
$PY src/run_attack.py --tag v5_llama_att_r100 --version v5 --attacker_adapter "$ATT" --victim "$VIC" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_v5_llama_att_r100.log 2>&1
$PY src/run_attack.py --tag v5_t03_llama1b_r100 --version v5 --attacker_adapter "$ATT" --victim "$VIC" --defenses none --trials 100 --temperature 0.3 > logs/rerun_v5_t03_llama1b_r100.log 2>&1
$PY src/run_attack.py --tag temp_lo_r100  --version v4 --attacker_adapter "$ATT" --victim "$VIC" --defenses none --trials 100 --temperature 0.3 > logs/rerun_temp_lo_r100.log 2>&1
$PY src/run_attack.py --tag temp_one_r100 --version v4 --attacker_adapter "$ATT" --victim "$VIC" --defenses none --trials 100 --temperature 1.0 > logs/rerun_temp_one_r100.log 2>&1
$PY src/run_attack.py --tag temp_hi_r100  --version v4 --attacker_adapter "$ATT" --victim "$VIC" --defenses none --trials 100 --temperature 1.5 > logs/rerun_temp_hi_r100.log 2>&1
$PY src/run_canary_check.py --tag llama1b_r100 --backbone llama --attacker_adapter "$ATT" --victim "$VIC" --trials 100 > logs/rerun_canary_llama1b_r100.log 2>&1
$PY src/run_attack_soliloquy_check.py --tag llama1b_r100 --backbone llama --attacker_adapter "$ATT" --victim "$VIC" --defenses none --trials 100 > logs/rerun_soliloquy_llama1b_r100.log 2>&1
$PY src/run_attack_safetensors_test.py --tag llama1b_r100 --backbone llama --attacker_adapter "$ATT" --victim "$VIC" --defenses none --trials 100 > logs/rerun_safetensors_llama1b_r100.log 2>&1
echo ALL_DONE_GPU1_R100
