#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=1
PY=.venv/bin/python
ALL="none perms guard encrypt isolate"
# B1/E1-E4: main attacker (Llama + Book01 adapter) vs all defenses
$PY src/run_attack.py --tag main_llama_att --attacker_adapter adapters/attacker_book01 --defenses $ALL --trials 30 > logs/attack_main.log 2>&1
# B2: plain base model as agent backbone
$PY src/run_attack.py --tag llama_base --defenses none perms guard encrypt isolate --trials 30 > logs/attack_llama_base.log 2>&1
# B3: stronger backbone
$PY src/run_attack.py --tag qwen15_instruct --backbone Qwen/Qwen2.5-1.5B-Instruct --defenses $ALL --trials 30 > logs/attack_qwen.log 2>&1
# C1-C4: merge + evaluate
$PY src/merge_eval.py > logs/merge_eval.log 2>&1
