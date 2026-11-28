#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=2; PY=.venv/bin/python
# strong attacker (7B) - weak victim (1B). Cross-family -> text mode only.
# bs=2 + attn_implementation="eager": bs=8 OOM'd on a 40GB A100; the default (cudnn-fused) SDPA backward
# produced NaN losses under bf16+grad-checkpointing for this model/torch/driver combination (see
# query_extract_sizes.py's attn_implementation="eager" comment and RESULTS.md).
for Q in 100 500 2000; do
  $PY src/query_extract_sizes.py --victim_family llama1b --attacker_family qwen7b --mode text --q $Q --bs 2 --lr 5e-5 --grad_ckpt > logs/sizes_qwen7b_attacks_llama1b_q$Q.log 2>&1
done
