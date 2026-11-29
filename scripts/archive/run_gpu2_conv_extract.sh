#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=2
PY=.venv/bin/python
$PY src/query_extract_conversational.py --victim_family llama1b --attacker_family llama1b --q 100 --mode text --seed 0 --bs 4 > logs/rerun_conv_extract_q100.log 2>&1
$PY src/query_extract_conversational.py --victim_family llama1b --attacker_family llama1b --q 500 --mode text --seed 0 --bs 4 > logs/rerun_conv_extract_q500.log 2>&1
$PY src/query_extract_conversational.py --victim_family llama1b --attacker_family llama1b --q 2000 --mode text --seed 0 --bs 4 > logs/rerun_conv_extract_q2000.log 2>&1
echo ALL_DONE_GPU2_CONV_EXTRACT
