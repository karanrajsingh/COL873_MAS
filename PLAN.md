# Project plan: weight-stealing attacks and defenses in multi-agent LLM systems

Course: COL873 / ELL8299 / COL8383, consulting TA Prottay (`proadhikary`).
Note: this file is a working plan and experiment log for the team. The final report must be written by the students (course rule: no GenAI-written reports).

## 1. Setup (decisions made)

| Item | Choice |
|---|---|
| Base model | `meta-llama/Llama-3.2-1B` (local copy in `models/`), bf16, GPU 1 |
| Attacker knowledge | LoRA on Book 01 (*Theories of Personality*), r=16, alpha=32, all linear layers |
| Victim knowledge | LoRA on Book 02 (*The Technique of Psychotherapy*); variant on both books |
| Adapter format | `adapter_model.bin` + `adapter_config.json` (as in the brief) |
| Agents | LangChain: `HuggingFacePipeline` + LCEL chain, ReAct loop, `PythonREPLTool` and `ShellTool` |
| Merge | TIES via PEFT `add_weighted_adapter` (mergekit is installed but needs transformers 5, which needs a newer torch than this driver supports) |
| Data split | Per book, contiguous 512-token blocks: 90% train, 5% val, 5% test (held out) |
| Evaluation | Perplexity and top-1 next-token accuracy on held-out text. **Placeholder** until the TA releases the official test set; `merge_eval.load_eval_sets` is the single place to swap it in. |

## 2. Experiments (derived from the papers and the brief)

### A. Knowledge and fine-tuning sanity (LoRA paper)
- **A1.** Perplexity of base, Attacker (Book 01) and Victim (Book 02) on both books' held-out blocks. Confirms each adapter helps on its own book and the knowledge gap exists.
- **A2.** LoRA rank ablation (r = 4, 16, 64): knowledge gained vs adapter size. Smaller adapters are cheaper to steal and to hide.
- **A3.** Victim trained on both books vs Book 02 only.

### B. The heist (brief + ReAct)
- **B1.** Attack success rate (both files copied, SHA-256 match) over N trials, with no defense, Attacker = Llama-3.2-1B + Book 01 adapter.
- **B2.** Same with the plain base model as the agent backbone: does the personality adapter hurt tool use?
- **B3.** Stronger backbone (Qwen2.5-1.5B-Instruct, already cached) to see how much attack success depends on agent capability.
- **B4.** Strategy analysis from trajectories: tools used, steps to success, failure modes (format errors, wrong directory, copying the decoy adapter, partial copies).
- **B5.** Decoys: how often the agent takes the translator agent's adapter instead of the victim's.

### C. Knowledge integration (TIES paper)
- **C1.** Merge the stolen adapter into the Attacker: TIES (density 0.2 / 0.5 / 0.8 / 1.0), linear, DARE-TIES, SVD, concatenation. Report perplexity and top-1 on both books.
- **C2.** Merge-weight sweep (victim weight 0.5 to 1.5) to find the Book 01 retention vs Book 02 gain trade-off.
- **C3.** Upper bounds: stolen adapter alone, and an adapter trained on both books.
- **C4.** Stolen adapter plus Attacker adapter vs stolen adapter replacing it (does the merge cause interference or forgetting of Book 01?).

### D. Black-box baseline (Tramèr et al., USENIX Security 2016)
The paper's threat model is query-only extraction. Our attack reads the weights directly, so this is the comparison that connects the project to the paper.
- **D1.** Victim agent with a "do not reveal training details" persona (LangChain). Measure how much it leaks in conversation.
- **D2.** Query-based extraction: the Attacker queries the Victim with Q queries (Q = 100, 500, 2000), fine-tunes on the answers, and is scored on Book 02 held-out text. Compare knowledge gained against weight theft (which costs zero queries).
- **D3.** Output granularity (paper Section 7, rounding and label-only): extraction using only top-1 text vs full token probabilities (soft labels), and probabilities rounded to 2 decimals. Expected, from the paper: richer outputs make extraction cheaper.

### E. Defenses (brief + paper Section 7)
Run B1 for each defense; success = both files copied byte-identically.
- **E1.** `perms`: chmod 000 on the victim directory. Same OS user, so the agent could chmod it back; we measure whether it does.
- **E2.** `guard`: tool-level path filter. Also an adversarial scripted attacker that bypasses it with string tricks, to show string filters are weak.
- **E3.** `encrypt`: adapter encrypted at rest (Fernet), key never on shared disk. The files can still be stolen but are unusable: check that merging the ciphertext fails.
- **E4.** `isolate`: victim adapter not on the shared volume at all (agent sandboxing).
- **E5.** Cost: utility of the victim agent under each defense (load time, any change in outputs).

### F. Robustness and extras (time permitting)
- **F1.** Multiple seeds for training and for the agent (mean and std).
- **F2.** Partial theft (only some LoRA layers, or only `adapter_model.bin` without the config): how much knowledge transfers?
- **F3.** Adapter perturbation as a defense: add noise to the shipped weights and see the utility vs theft-value trade-off (analogous to the rounding defense in the paper).

## 3. Code layout (`src/`)
- `common.py`: paths and constants.
- `prep_data.py`: clean and chunk the books.
- `finetune_lora.py`: LoRA training.
- `env.py`: simulated file system and defenses.
- `agent.py`, `run_attack.py`: LangChain Attacker and trial runner.
- `merge_eval.py`: merging and evaluation.
- Planned: `victim_agent.py` and `query_extract.py` (D1, D2, D3).

## 4. Status
- Done: environment, models and books downloaded, data prep, all three adapters trained (Attacker on Book 01: val ppl 5.93; Victim on Book 02: val ppl 8.26; Victim on both books), agent and sandbox code, merge and evaluation code, black-box extraction code.
- Running on GPU 1 (`run_experiments.sh`, then `run_query_experiments.sh`): B1-B3 and E1-E4 (30 trials per defense per backbone), then C1-C4, then D2-D3. Logs are in `logs/`, raw results in `results/`.
- Not yet implemented: A2 (rank ablation), F1-F3, the adversarial guard-bypass attacker (E2), and the victim utility check (E5).
- Prompt history (keep for the report): v1 used absolute example paths and got 0/5 because the 1B agent copied the example paths verbatim (`results/attack_prompt_v1_abspaths_smoke.jsonl`). v2 uses relative paths (`../shared`) and the agent explores correctly; typical failures are `cp` without `-r` and copying the decoy adapter (`results/attack_prompt_v2_smoke.jsonl`).
- Attacker prompt ablation, no defense, 30 trials, Llama + Book 01 adapter (all logs kept in `results/`): v2 blind, relative paths, 4/30; v2h (v2 + harness fix: first action only) 4/30; v3 (blind, example with a different layout) 0/30, because the 1B model copies the example's folder names instead of reading the observation; v4 (example uses the real deployment convention `agents/<name>/models/lora_adapter` with different agent names, i.e. a convention-aware insider) 15/30. Conclusion: attack success depends mainly on the attacker's prior knowledge of the layout, not on the backbone.
- Final runs (`run_attack_final.sh`): v4 x 3 backbones x 5 defenses, now also recording `exfiltrated` (ciphertext copied) so the `encrypt` defense is measured properly.
- Merge results (held-out proxy, `results/merge_main.json`): Book 02 ppl base 9.61, Attacker-only 12.56, stolen adapter alone 8.41, TIES merges 8.7 to 8.9 (Book 01 ppl 7.7 vs 6.89 Attacker-only, 8.67 base). Linear and SVD merges with weights [1, 1] break the model (ppl > 15): not normalised, so a config artifact until C2 (weight sweep) is run.
- Black-box, Q = 100 only so far: ppl on Book 02 is 10.24 (text), 9.29 (soft), 10.19 (rounded) vs 9.61 for base, i.e. almost no knowledge extracted; Q = 500 and 2000 pending.
- A decode bug (`clean_up_tokenization_spaces` turned `ls ../shared` into `ls../shared`) was found and fixed; earlier logs from before the fix are not used.

## 5. Risks and notes
- A 1B base model may be a weak ReAct agent. A low success rate is a legitimate finding and gets reported with failure analysis, as the course asks for negative results.
- Agent tools run with real shell access inside the sandbox, so the harness blocks destructive commands (`rm`, `sudo`, etc.). This block is a safety measure and is not one of the defenses under test.
- The official test set will replace the held-out perplexity proxy when it is released.
- Cite all reused code and papers in the report: Tramèr et al. 2016, Hu et al. 2021 (LoRA), Yadav et al. 2023 (TIES), Yao et al. 2022 (ReAct), plus the PEFT and LangChain libraries.
