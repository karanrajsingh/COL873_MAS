#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
rm -f results/skill_library.json
# Multi-agent self-refining Attacker (Planner+Executor+Critic, Reflexion-lite retry, skill library),
# meta-llama backbones only. 15 trials (not 30, like the single-agent grid): each trial costs up to
# max_steps*max_retries*3 LLM calls (two models), far more expensive per-trial than the single-agent loop.
$PY src/run_attack_multi.py --tag llama_planexeccrit --defenses none perms guard encrypt isolate --trials 15 > logs/attack_multi_llama_planexeccrit.log 2>&1
echo ALL_DONE_GPU3
