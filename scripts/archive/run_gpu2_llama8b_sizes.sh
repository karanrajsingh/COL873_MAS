#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=2; PY=.venv/bin/python
# Both combos below need adapters/victim_book02_llama8b, which GPU0 trains first -- wait for it rather than
# racing (poll, since this runs unattended in the background).
echo "waiting for adapters/victim_book02_llama8b ..."
until [ -f adapters/victim_book02_llama8b/adapter_model.bin ]; do sleep 30; done
echo "victim_book02_llama8b ready, proceeding"

# weak attacker (llama1b) - strong victim (llama8b): cross-size but SAME family -> text mode (and soft/round2
# are now also tokenizer-valid for this pair, unlike the qwen7b case; see common.same_tokenizer()).
for Q in 100 500 2000; do
  $PY src/query_extract_sizes.py --victim_family llama8b --attacker_family llama1b --mode text --q $Q > logs/sizes_llama1b_attacks_llama8b_text_q$Q.log 2>&1
  $PY src/query_extract_sizes.py --victim_family llama8b --attacker_family llama1b --mode soft --q $Q > logs/sizes_llama1b_attacks_llama8b_soft_q$Q.log 2>&1
done

# strong attacker (llama8b) - strong victim (llama8b): same family -> all three modes. bs=2, eager attn, lr=5e-5.
for Q in 100 500 2000; do
  $PY src/query_extract_sizes.py --victim_family llama8b --attacker_family llama8b --mode text  --bs 2 --lr 5e-5 --q $Q --grad_ckpt > logs/sizes_llama8b_attacks_llama8b_text_q$Q.log 2>&1
  $PY src/query_extract_sizes.py --victim_family llama8b --attacker_family llama8b --mode soft  --bs 2 --lr 5e-5 --q $Q --grad_ckpt > logs/sizes_llama8b_attacks_llama8b_soft_q$Q.log 2>&1
  $PY src/query_extract_sizes.py --victim_family llama8b --attacker_family llama8b --mode round2 --bs 2 --lr 5e-5 --q $Q --grad_ckpt > logs/sizes_llama8b_attacks_llama8b_round2_q$Q.log 2>&1
done
echo ALL_DONE_GPU2
