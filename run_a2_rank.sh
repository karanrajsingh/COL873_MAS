#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
# A2 (Should): LoRA rank ablation, r in {4, 64} (16 is the existing main run). alpha = 2*r throughout, matching
# the existing r=16/alpha=32 scaling ratio, so the comparison isolates rank/capacity, not alpha/r scale.
for R in 4 64; do
  A=$((2*R))
  $PY src/finetune_lora.py --books book01 --out adapters/attacker_book01_r$R --epochs 2 --r $R --alpha $A > logs/ft_attacker_book01_r$R.log 2>&1
  $PY src/finetune_lora.py --books book02 --out adapters/victim_book02_r$R  --epochs 2 --r $R --alpha $A > logs/ft_victim_book02_r$R.log 2>&1
  $PY src/merge_eval.py --attacker adapters/attacker_book01_r$R --stolen adapters/victim_book02_r$R --out results/merge_r$R.json > logs/merge_r$R.log 2>&1
  python3 -c "import os,json; sz=os.path.getsize('adapters/victim_book02_r$R/adapter_model.bin'); d=json.load(open('results/merge_r$R.json')); d['_adapter_bytes']=sz; json.dump(d, open('results/merge_r$R.json','w'), indent=1)"
done
echo ALL_DONE_A2
