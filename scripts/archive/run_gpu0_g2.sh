#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=0; PY=.venv/bin/python
# G2: Planner+Executor (no Critic/retry/skill-lib), meta-llama only. Two variants:
#   (a) weak/weak: Planner=Executor=Llama1B -- isolates whether role-split ALONE helps a weak backbone.
#   (b) strong-planner/weak-executor: Planner=Llama-3.1-8B, Executor=Llama1B -- comparable to agent_multi.py's
#       7.4 result, isolating what Critic+Reflexion+skill-lib added on top of the bare role split.
$PY src/run_attack_planner_executor.py --tag weakweak --planner_backbone llama --executor_backbone llama \
  --defenses none perms guard encrypt isolate --trials 15 > logs/planexec_weakweak.log 2>&1
$PY src/run_attack_planner_executor.py --tag strongplan_weakexec --planner_backbone meta-llama/Llama-3.1-8B --executor_backbone llama \
  --defenses none perms guard encrypt isolate --trials 15 > logs/planexec_strongplan_weakexec.log 2>&1
echo ALL_DONE_GPU0_G2
