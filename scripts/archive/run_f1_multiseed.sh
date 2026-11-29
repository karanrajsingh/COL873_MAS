#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=0; PY=.venv/bin/python
# F1 (Must): multi-seed error bars on two single-point headline numbers.
# (a) Merge ppl (TIES, llama1b, seed=0 already gives book02 ppl 8.86): retrain attacker/victim at 2 more seeds
#     (new dirs, does NOT touch the main adapters/attacker_book01 or victim_book02 used everywhere else) and
#     merge_eval each, so the headline number becomes mean +/- std over 3 independent training runs.
for S in 1 2; do
  $PY src/finetune_lora.py --books book01 --out adapters/attacker_book01_seed$S --epochs 2 --seed $S > logs/ft_attacker_book01_seed$S.log 2>&1
  $PY src/finetune_lora.py --books book02 --out adapters/victim_book02_seed$S  --epochs 2 --seed $S > logs/ft_victim_book02_seed$S.log 2>&1
  $PY src/merge_eval.py --attacker adapters/attacker_book01_seed$S --stolen adapters/victim_book02_seed$S --out results/merge_seed$S.json > logs/merge_seed$S.log 2>&1
done

# (b) Soft-label "beats weight theft" claim (llama8b-llama8b, q=2000 -- the headline cell, seed=0 covered by the
#     main sizes grid on GPU2): add seeds 1,2 only for this one cell, not the full q=100/500/2000 sweep x3.
echo "waiting for adapters/victim_book02_llama8b (GPU1 training) ..."
until [ -f adapters/victim_book02_llama8b/adapter_model.bin ]; do sleep 30; done
for S in 1 2; do
  $PY src/query_extract_sizes.py --victim_family llama8b --attacker_family llama8b --mode soft --bs 2 --lr 5e-5 --q 2000 --seed $S --grad_ckpt > logs/sizes_llama8b_attacks_llama8b_soft_q2000_seed$S.log 2>&1
done
echo ALL_DONE_F1
