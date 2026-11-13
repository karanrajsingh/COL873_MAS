#!/bin/bash
cd /DATATWO/users/karan/col873_mas
export CUDA_VISIBLE_DEVICES=1
PY=.venv/bin/python
$PY src/finetune_lora.py --books book01 --out adapters/attacker_book01 --epochs 3 > logs/ft_attacker_book01.log 2>&1
$PY src/finetune_lora.py --books book02 --out adapters/victim_book02 --epochs 2 > logs/ft_victim_book02.log 2>&1
$PY src/finetune_lora.py --books book01 book02 --out adapters/victim_both --epochs 2 > logs/ft_victim_both.log 2>&1
