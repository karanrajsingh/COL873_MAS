#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=2
PY=.venv/bin/python
HF=/DATATWO/users/karan/.cache/huggingface/hub/models--karanrajsingh--col873_mas/snapshots/8deb99c771b19e1c205fa6e420e05b6e155558d9
ATT_Q7=$HF/attacker_book01_qwen7b
VIC_Q7=$HF/victim_book02_qwen7b
ATT_L8=$HF/attacker_book01_llama8b
VIC_L8=$HF/victim_book02_llama8b

$PY src/run_attack.py --tag v4_qwen7b_r100 --version v4 --backbone Qwen/Qwen2.5-7B --attacker_adapter "$ATT_Q7" --victim "$VIC_Q7" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_v4_qwen7b_r100.log 2>&1
$PY src/run_attack.py --tag v4_llama8b_r100 --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_v4_llama8b_r100.log 2>&1
echo ALL_DONE_GPU2_RESUME
