#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=2; PY=.venv/bin/python
FAMILY=qwen1.5b $PY src/finetune_lora.py --books book01 --out adapters/attacker_book01_qwen1.5b --epochs 3 > logs/ft_attacker_book01_qwen1.5b.log 2>&1
FAMILY=qwen1.5b $PY src/finetune_lora.py --books book02 --out adapters/victim_book02_qwen1.5b  --epochs 2 > logs/ft_victim_book02_qwen1.5b.log 2>&1
