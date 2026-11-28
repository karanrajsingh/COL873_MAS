#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
# E2b, multi-agent architecture: does allowlist also hold against the Planner+Executor+Critic design?
$PY src/run_attack_multi.py --tag allowlist --defenses allowlist --trials 15 > logs/attack_multi_allowlist.log 2>&1
echo ALL_DONE_E2B_MULTI
