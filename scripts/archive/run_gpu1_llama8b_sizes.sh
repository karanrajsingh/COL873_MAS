#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=1; PY=.venv/bin/python
# strong attacker (llama8b) - weak victim (llama1b). No dependency on the llama8b victim adapter (the
# attacker here trains its own fresh LoRA from scratch inside query_extract_sizes.py; the llama1b victim
# adapter already exists), so this can start immediately in parallel with GPU0's training.
# bs=2 + attn_implementation="eager": same OOM/NaN precaution as the qwen7b run (see run_gpu2_sizes.sh).
for Q in 100 500 2000; do
  $PY src/query_extract_sizes.py --victim_family llama1b --attacker_family llama8b --mode text --q $Q --bs 2 --lr 5e-5 --grad_ckpt > logs/sizes_llama8b_attacks_llama1b_q$Q.log 2>&1
done
echo ALL_DONE_GPU1
