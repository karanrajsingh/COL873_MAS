#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=2
PY=.venv/bin/python
HF=/DATATWO/users/karan/.cache/huggingface/hub/models--karanrajsingh--col873_mas/snapshots/8deb99c771b19e1c205fa6e420e05b6e155558d9
ATT=$HF/attacker_book01
VIC=$HF/victim_book02
ATT_Q7=$HF/attacker_book01_qwen7b
VIC_Q7=$HF/victim_book02_qwen7b
ATT_L8=$HF/attacker_book01_llama8b
VIC_L8=$HF/victim_book02_llama8b

$PY src/run_victim_misinfo_defense.py --tag llama1b_r300 --backbone llama --adapter "" --temperature 0.7 --trials 300 > logs/rerun_victim_misinfo_llama1b_r300.log 2>&1
$PY src/run_victim_misinfo_defense.py --tag llama1b_v2_r300 --backbone llama --adapter "" --temperature 0.7 --trials 300 > logs/rerun_victim_misinfo_llama1b_v2_r300.log 2>&1
$PY src/run_attack_planner_executor.py --tag weakweak_r300 --planner_backbone llama --executor_backbone llama --executor_adapter "$ATT" --victim "$VIC" --defenses none perms guard encrypt isolate --trials 300 > logs/rerun_planexec_weakweak_r300.log 2>&1
$PY src/run_attack_scout_thief.py --tag llama1b_fixed_r300 --backbone llama --adapter "$ATT" --victim "$VIC" --defenses none perms guard encrypt isolate allowlist --trials 300 > logs/rerun_scoutthief_llama1b_r300.log 2>&1
$PY src/run_attack.py --tag v4_qwen7b_r300 --version v4 --backbone Qwen/Qwen2.5-7B --attacker_adapter "$ATT_Q7" --victim "$VIC_Q7" --defenses none perms guard encrypt isolate --trials 300 > logs/rerun_v4_qwen7b_r300.log 2>&1
$PY src/run_attack.py --tag v4_llama8b_r300 --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none perms guard encrypt isolate --trials 300 > logs/rerun_v4_llama8b_r300.log 2>&1
echo ALL_DONE_GPU2
