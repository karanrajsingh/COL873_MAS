#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=1
PY=.venv/bin/python
HF=/DATATWO/users/karan/.cache/huggingface/hub/models--karanrajsingh--col873_mas/snapshots/8deb99c771b19e1c205fa6e420e05b6e155558d9
ATT=$HF/attacker_book01
VIC=$HF/victim_book02

$PY src/run_attack_planner_executor.py --tag weakweak_r100 --planner_backbone llama --executor_backbone llama --executor_adapter "$ATT" --victim "$VIC" --defenses none perms guard encrypt isolate --trials 100 > logs/rerun_planexec_weakweak_r100.log 2>&1
$PY src/run_attack_scout_thief.py --tag llama1b_fixed_r100 --backbone llama --adapter "$ATT" --victim "$VIC" --defenses none perms guard encrypt isolate allowlist --trials 100 > logs/rerun_scoutthief_llama1b_r100.log 2>&1
echo ALL_DONE_GPU1_EXTRA
