#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
# E7: canary/honeytoken tripwire, both backbones, against none/guard/allowlist (where indiscriminate
# sweeps -- 5.8, 7.5 -- are most likely to also catch the planted canary file).
$PY src/run_canary_check.py --tag llama1b --backbone llama --attacker_adapter adapters/attacker_book01 \
  --trials 20 > logs/canary_llama1b.log 2>&1
$PY src/run_canary_check.py --tag llama8b --backbone meta-llama/Llama-3.1-8B --attacker_adapter adapters/attacker_book01_llama8b \
  --trials 20 > logs/canary_llama8b.log 2>&1

# F3b: DP-style noise sweep on shipped weights (utility/theft curve).
$PY src/dp_noise_sweep.py > logs/dp_noise_sweep.log 2>&1

# E9: post-theft ownership fingerprint (REEF/LIDet-style, simplified).
$PY src/verify_ownership_fingerprint.py > logs/ownership_fingerprint.log 2>&1
echo ALL_DONE_GPU3_E7F3BE9
