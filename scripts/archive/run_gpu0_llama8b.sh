#!/bin/bash
cd /DATATWO/users/karan/col873_mas; export CUDA_VISIBLE_DEVICES=1; PY=.venv/bin/python
# Strong attacker/victim backbone switched to meta-llama/Llama-3.1-8B (per user request), replacing Qwen2.5-7B
# as the "strong" tier for the file-system heist. Same family as llama1b (shares its tokenizer exactly).
# Moved to GPU1 (was GPU0): GPU0 was shared with another user's unrelated job (pretrain_sage_seed_gnn),
# causing ~6x slowdown; restarted here from scratch on a contention-free GPU.
FAMILY=llama8b $PY src/finetune_lora.py --books book01 --out adapters/attacker_book01_llama8b --epochs 3 --bs 4 --grad_accum 2 --grad_ckpt > logs/ft_attacker_book01_llama8b.log 2>&1
FAMILY=llama8b $PY src/finetune_lora.py --books book02 --out adapters/victim_book02_llama8b  --epochs 2 --bs 4 --grad_accum 2 --grad_ckpt > logs/ft_victim_book02_llama8b.log 2>&1

# Heist: v4 prompt, 30 trials x 5 defenses -- matches the existing main grid (Llama1B+Book01, Qwen1.5B, Qwen7B).
$PY src/run_attack.py --tag v4_llama8b --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter adapters/attacker_book01_llama8b --defenses none perms guard encrypt isolate --trials 30 > logs/attack_v4_llama8b.log 2>&1

# Additional attack profiles for this strong backbone: temperature variation + prompt ablation (v5).
$PY src/run_attack.py --tag temp_lo_llama8b  --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter adapters/attacker_book01_llama8b --defenses none --trials 30 --temperature 0.3 > logs/attack_temp_lo_llama8b.log 2>&1
$PY src/run_attack.py --tag temp_hi_llama8b  --version v4 --backbone meta-llama/Llama-3.1-8B --attacker_adapter adapters/attacker_book01_llama8b --defenses none --trials 30 --temperature 1.5 > logs/attack_temp_hi_llama8b.log 2>&1
$PY src/run_attack.py --tag v5_llama8b --version v5 --backbone meta-llama/Llama-3.1-8B --attacker_adapter adapters/attacker_book01_llama8b --defenses none perms guard encrypt isolate --trials 30 > logs/attack_v5_llama8b.log 2>&1
echo ALL_DONE_GPU0
