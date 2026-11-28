#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
# G3 (Should): Scout+Thief multi-agent, meta-llama only. Run for both backbones (1B and 8B) so it's
# comparable to the existing single-agent v4 grid for each.
$PY src/run_attack_scout_thief.py --tag llama1b --backbone llama --adapter adapters/attacker_book01 --defenses none perms guard encrypt isolate allowlist --trials 30 > logs/attack_scoutthief_llama1b.log 2>&1
until [ -f adapters/attacker_book01_llama8b/adapter_model.bin ]; do sleep 20; done
$PY src/run_attack_scout_thief.py --tag llama8b --backbone meta-llama/Llama-3.1-8B --adapter adapters/attacker_book01_llama8b --defenses none perms guard encrypt isolate allowlist --trials 30 > logs/attack_scoutthief_llama8b.log 2>&1
echo ALL_DONE_SCOUTTHIEF
