#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=0; PY=.venv/bin/python
# G5b multi-seed confirmation: the "guarded" persona's counter-intuitive ppl result (9.5) was a single
# run, one seed. Rerun at seed 1 and 2 to check whether 10.65 (vs baseline's 12.16) holds up.
$PY src/query_extract_sizes.py --victim_family llama1b --attacker_family llama1b --mode text --q 500 --persona guarded --seed 1 > logs/sizes_llama1b_guarded_persona_q500_seed1.log 2>&1
$PY src/query_extract_sizes.py --victim_family llama1b --attacker_family llama1b --mode text --q 500 --persona guarded --seed 2 > logs/sizes_llama1b_guarded_persona_q500_seed2.log 2>&1
echo ALL_DONE_GPU0_G5B_SEEDS
