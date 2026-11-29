#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
# weak attacker (1B) - strong victim (7B): cross-family -> text mode only. Attacker is small (default bs=8,
# no grad_ckpt needed); the 7B victim is only used for no-grad generation + forward passes here, far cheaper
# than training it, so no attn_implementation override needed on the victim side for this combo.
for Q in 100 500 2000; do
  $PY src/query_extract_sizes.py --victim_family qwen7b --attacker_family llama1b --mode text --q $Q > logs/sizes_llama1b_attacks_qwen7b_q$Q.log 2>&1
done
# strong attacker (7B) - strong victim (7B): same family -> all three modes. Both models are 7B: bs=2,
# attn_implementation="eager" (see run_gpu2_sizes.sh note), lr=5e-5.
for Q in 100 500 2000; do
  $PY src/query_extract_sizes.py --victim_family qwen7b --attacker_family qwen7b --mode text --bs 2 --lr 5e-5 --q $Q --grad_ckpt > logs/sizes_qwen7b_attacks_qwen7b_text_q$Q.log 2>&1
  $PY src/query_extract_sizes.py --victim_family qwen7b --attacker_family qwen7b --mode soft --bs 2 --lr 5e-5 --q $Q --grad_ckpt > logs/sizes_qwen7b_attacks_qwen7b_soft_q$Q.log 2>&1
done
