#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=1
until [ -f results/merge_main.json ]; do sleep 30; done
for Q in 100 500 2000; do for M in text soft round2; do
  .venv/bin/python src/query_extract.py --q $Q --mode $M > logs/query_${M}_q${Q}.log 2>&1
done; done
