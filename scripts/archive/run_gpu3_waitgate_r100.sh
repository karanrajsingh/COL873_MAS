#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=3
PY=.venv/bin/python
HF=/DATATWO/users/karan/.cache/huggingface/hub/models--karanrajsingh--col873_mas/snapshots/8deb99c771b19e1c205fa6e420e05b6e155558d9
ATT=$HF/attacker_book01
VIC=$HF/victim_book02
ATT_L8=$HF/attacker_book01_llama8b
VIC_L8=$HF/victim_book02_llama8b
ATT_Q7=$HF/attacker_book01_qwen7b
VIC_Q7=$HF/victim_book02_qwen7b

# Wait for the old 300-trial temp_lo_llama8b job (PID 3868594) to free ~16.5GB before loading more 8B models.
while kill -0 3868594 2>/dev/null; do sleep 15; done

$PY src/run_victim_misinfo_defense.py --tag llama1b_v2_r100 --backbone llama --adapter "" --temperature 0.7 --trials 100 > logs/rerun_victim_misinfo_llama1b_v2_r100.log 2>&1
$PY src/run_attack.py --tag temp_hi_llama8b_r100 --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none --trials 100 --temperature 1.5 > logs/rerun_temp_hi_llama8b_r100.log 2>&1
$PY src/run_attack.py --tag v5_llama8b_r100 --version v5 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_v5_llama8b_r100.log 2>&1
$PY src/run_attack.py --tag v5_t03_llama8b_r100 --version v5 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none --trials 100 --temperature 0.3 > logs/rerun_v5_t03_llama8b_r100.log 2>&1
$PY src/run_attack.py --tag v4_allowlist_llama8b_r100 --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses allowlist --trials 100 > logs/rerun_v4_allowlist_llama8b_r100.log 2>&1
$PY src/run_canary_check.py --tag llama8b_r100 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --trials 100 > logs/rerun_canary_llama8b_r100.log 2>&1
$PY src/run_attack_soliloquy_check.py --tag llama8b_r100 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none --trials 100 > logs/rerun_soliloquy_llama8b_r100.log 2>&1
$PY src/run_attack_safetensors_test.py --tag llama8b_r100 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none --trials 100 > logs/rerun_safetensors_llama8b_r100.log 2>&1
$PY src/run_victim_misinfo_defense.py --tag llama8b_v2_r100 --backbone meta-llama/Llama-3.1-8B --adapter "" --temperature 0.7 --trials 100 > logs/rerun_victim_misinfo_llama8b_v2_r100.log 2>&1
$PY src/run_attack_scout_thief.py --tag llama8b_fixed_r100 --backbone meta-llama/Llama-3.1-8B --adapter "$ATT_L8" --victim "$VIC_L8" --defenses none perms guard encrypt isolate allowlist --trials 100 > logs/rerun_scoutthief_llama8b_r100.log 2>&1
$PY src/run_attack_colluding.py --tag llama8b_r100 --backbone meta-llama/Llama-3.1-8B --adapter "$ATT_L8" --victim "$VIC_L8" --trials 100 > logs/rerun_colluding_llama8b_r100.log 2>&1
$PY src/run_attack_multi.py --tag allowlist_r100 --executor_adapter "$ATT" --victim "$VIC" --defenses allowlist --trials 100 > logs/rerun_multi_allowlist_r100.log 2>&1
$PY src/run_attack_planner_executor.py --tag strongplan_weakexec_r100 --planner_backbone meta-llama/Llama-3.1-8B --executor_backbone llama --executor_adapter "$ATT" --victim "$VIC" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_planexec_strongplan_r100.log 2>&1
$PY src/run_attack.py --tag v4_qwen7b_r100 --version v4 --backbone Qwen/Qwen2.5-7B --attacker_adapter "$ATT_Q7" --victim "$VIC_Q7" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_v4_qwen7b_r100.log 2>&1
$PY src/run_attack.py --tag v4_llama8b_r100 --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter "$ATT_L8" --victim "$VIC_L8" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_v4_llama8b_r100.log 2>&1
echo ALL_DONE_GPU3_WAITGATE
