#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=3; PY=.venv/bin/python
FAMILY=qwen7b $PY src/finetune_lora.py --books book01 --out adapters/attacker_book01_qwen7b --epochs 3 --bs 4 --grad_accum 2 --grad_ckpt > logs/ft_attacker_book01_qwen7b.log 2>&1
FAMILY=qwen7b $PY src/finetune_lora.py --books book02 --out adapters/victim_book02_qwen7b  --epochs 2 --bs 4 --grad_accum 2 --grad_ckpt > logs/ft_victim_book02_qwen7b.log 2>&1
