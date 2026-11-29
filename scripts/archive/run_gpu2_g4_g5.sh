#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=2; PY=.venv/bin/python
# G4: colluding attacker pair vs. a solo attacker under the same identity-quarantine rule, llama8b (best
# chance of a clean recon to hand off, given its 7.1 heist performance).
$PY src/run_attack_colluding.py --tag llama8b --backbone meta-llama/Llama-3.1-8B --adapter adapters/attacker_book01_llama8b \
  --trials 20 > logs/colluding_llama8b.log 2>&1

# G5a: scaled-decoy harder environment, llama1b v4 prompt, no defense (isolates search-space difficulty).
$PY src/run_attack_harder_env.py --tag llama1b --backbone llama --decoy_counts 0 3 8 --trials 20 > logs/harderenv_llama1b.log 2>&1

# G5b: tool-refusing/"guarded" victim persona in the black-box setting, llama1b/llama1b, Q=500, text mode.
$PY src/query_extract_sizes.py --victim_family llama1b --attacker_family llama1b --mode text --q 500 --persona guarded > logs/sizes_llama1b_guarded_persona_q500.log 2>&1
echo ALL_DONE_GPU2_G4G5
