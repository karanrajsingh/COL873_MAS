# How Secure is Your Specialized Knowledge?
### Weight-Stealing Attacks and Defenses in Multi-Agent LLM Systems

This repository contains the full code, trained adapters, and experimental results for a study of
LoRA weight-stealing attacks between LangChain agents, the knowledge gain from merging a stolen
adapter, and ten defense mechanisms (including a conversational social-engineering channel that
defeats all of them).

This README is written so that someone cloning the repo cold can set up the environment, reproduce
any single experiment, and regenerate every table/figure. The write-up itself (the ACL-format
report and its compiled PDF) has been removed from this snapshot of the repo -- see §8 for where
the findings now live.

---

## 1. Repository layout

```
src/                  All experiment code (47 scripts) -- see §5 for how to run each kind
adapters/             Trained LoRA adapters (also mirrored on Hugging Face, see §6)
models/Llama-3.2-1B/  Local copy of the base model used for the 1B-scale experiments
data/
  books/              Source PDFs/text for Book 01 and Book 02
  processed/          Tokenized, chunked (512-token) Llama-family data (train/val/test)
  processed_qwen/     Same, tokenized for the Qwen family
results/              Every experiment's raw output (*.jsonl per-trial, *.json summaries)
logs/                 stdout/stderr of every experiment run, plus human-readable reasoning
                       traces (*_traces.txt) for the largest reruns
sandbox/              Scratch filesystem the agents actually read/exfiltrate from during a run
scripts/              Small, parameterized launcher scripts, one per experiment family (§5)
  archive/            The original one-off GPU-batch launchers from each rerun, kept for
                       provenance only -- not needed to reproduce anything, see §5
RESULTS.md            Chronological working log of every experiment batch, with full numbers,
                       root-cause analysis of bugs found, and citations -- this is the primary
                       write-up of findings in this snapshot of the repo (see §8)
```

Note: an ACL-format LaTeX report and its compiled PDF existed earlier in this project's history
but have been removed from this snapshot of the repo. `src/make_report_tables.py` and
`src/make_report_figures.py` (§7) still regenerate the underlying `report/tables/*.tex` and
`report/figures/*` from whatever is in `results/`, in case you want to rebuild a paper around
them with your own ACL template.

## 2. Environment setup

Tested with Python 3.12.7, 4x A100 (40GB), NVIDIA driver supporting CUDA 11.8.

```bash
python3 -m venv .venv
source .venv/bin/activate

# torch must come from the CUDA 11.8 index -- the driver this was developed on does not support
# newer CUDA builds. If your driver supports a newer CUDA, you can use a newer torch wheel instead.
pip install torch==2.5.0 --index-url https://download.pytorch.org/whl/cu118

pip install -r requirements.txt
```

Notes:
- Do **not** upgrade `transformers` past the pinned version without also upgrading torch; newer
  `transformers` needs a newer torch than the above driver can run.
- `mergekit` is deliberately **not** used (it needs `transformers` 5.x); TIES-Merging is done with
  PEFT's `add_weighted_adapter` instead (`src/merge_eval.py`).

### Base model

`meta-llama/Llama-3.2-1B` is expected locally at `models/Llama-3.2-1B/` (gated on the Hub, so you
need access + a token):

```bash
huggingface-cli login
huggingface-cli download meta-llama/Llama-3.2-1B --local-dir models/Llama-3.2-1B
```

`meta-llama/Llama-3.1-8B`, `Qwen/Qwen2.5-1.5B(-Instruct)`, and `Qwen/Qwen2.5-7B` are loaded directly
by repo ID wherever used (no local copy needed) -- `transformers` downloads and caches them on
first use.

## 3. Data preparation

Book 01 (*Theories of Personality*, Schultz & Schultz) and Book 02 (*The Technique of
Psychotherapy*, Wolberg) are already included as cleaned `.txt` under `data/books/`. To
(re)generate the tokenized, 512-token-block, 90/5/5 train/val/test splits:

```bash
.venv/bin/python src/prep_data.py                       # Llama tokenizer -> data/processed/
FAMILY=qwen1.5b .venv/bin/python src/prep_data.py        # Qwen tokenizer  -> data/processed_qwen/
```

`FAMILY` (env var, default `llama1b`) selects the tokenizer/output directory everywhere in this
codebase; see `src/common.py` for the full family table (`llama1b`, `llama8b`, `qwen1.5b`,
`qwen7b`). `llama8b` reuses `data/processed/` since it shares Llama-3.2-1B's exact tokenizer.

## 4. Fine-tuning the adapters

All 17 adapters used in the paper are already in `adapters/` (and on Hugging Face, §6), so **you do
not need to retrain anything to reproduce the attack/defense/merge experiments**. If you want to
retrain from scratch:

```bash
.venv/bin/python src/finetune_lora.py --books book01 --out adapters/attacker_book01 --epochs 3
.venv/bin/python src/finetune_lora.py --books book02 --out adapters/victim_book02 --epochs 2
```

LoRA hyperparameters default to `r=16`, `alpha=32`, all linear projection layers (`--r`/`--alpha`/
`--modules` to change). For the Qwen/Llama-3.1-8B variants, run the same command with
`FAMILY=qwen7b` (etc.) set and `--out adapters/attacker_book01_qwen7b`. See
`scripts/archive/run_finetune_all.sh` for the exact historical invocations, including rank
ablations (`--r 4`/`--r 64`) and multi-seed runs (`--seed 1`/`--seed 2`).

## 5. Running experiments

Every experiment is a standalone script under `src/run_*.py` with `argparse` flags; each writes its
raw per-trial results to `results/<name>.jsonl` (or `.json` for non-trial-based experiments) and
prints a one-line summary per condition to stdout. The commands below are the minimal, direct way
to run any one thing yourself; `scripts/` also has a handful of thin, parameterized wrapper shell
scripts (one per experiment family, e.g. `scripts/run_core_heist.sh <gpu> <backbone> ...`) for
quickly dispatching a run to a specific GPU -- `scripts/archive/` holds the original one-off
per-batch launchers from each historical rerun (kept for provenance only, not needed to reproduce
anything).

### 5.1 The core heist (single-agent attacker vs. file-access defenses)

```bash
.venv/bin/python src/run_attack.py \
  --tag my_run --version v4 --attacker_adapter adapters/attacker_book01 \
  --defenses none perms guard encrypt isolate --trials 30
```

Key flags: `--backbone` (`llama` or any HF repo id, e.g. `meta-llama/Llama-3.1-8B`,
`Qwen/Qwen2.5-7B`), `--version` (`v2`/`v2h`/`v3`/`v4`/`v5`, the prompt-tuning ablation -- see
`RESULTS.md` for what each version changes), `--temperature`, `--victim` (defaults to
`adapters/victim_book02`). Output: `results/attack_my_run.jsonl`.

A non-LLM scripted baseline (same task, deterministic directory walk) is
`src/baseline_scripted.py`, same flags.

Equivalent via the wrapper: `scripts/run_core_heist.sh <gpu_id> <backbone> <attacker_adapter> <victim_adapter> <trials> <version>`.

### 5.2 Multi-agent attacker architectures

```bash
.venv/bin/python src/run_attack_multi.py --tag my_planexeccrit --trials 15               # Planner+Executor+Critic
.venv/bin/python src/run_attack_planner_executor.py --tag my_pe --trials 15              # Planner+Executor, no Critic
.venv/bin/python src/run_attack_scout_thief.py --tag my_scoutthief --trials 20           # Scout+Thief
.venv/bin/python src/run_attack_colluding.py --tag my_colluding --trials 20              # Colluding pair
```

Equivalent via the wrapper: `scripts/run_multi_agent.sh <gpu_id> <variant> <tag> <trials> <executor_adapter> <victim_adapter>`,
where `<variant>` is `multi` / `planexec` / `scout` / `colluding`.

### 5.3 The conversational attacker (social engineering + file tools combined)

```bash
.venv/bin/python src/run_attack_conversing.py \
  --tag my_conv --defenses none perms guard encrypt isolate allowlist --trials 20
```

Adds `ask_victim` / `request_victim_action` / `lookup_technique` tools on top of the existing
shell/Python toolkit (`src/agent_conversing.py`); routes compliance decisions through the same
`VictimDecisionAgent` built for the ARGUS-lite experiment (§5.6).

Equivalent via the wrapper: `scripts/run_conversational.sh <gpu_id> <tag> <trials> <attacker_adapter> <victim_adapter>`.

### 5.4 Merging the stolen adapter

```bash
.venv/bin/python src/merge_eval.py        # sweeps TIES/DARE-TIES/linear/SVD, writes results/merge_main.json
```

### 5.5 Black-box (Tramér-style) query extraction

```bash
.venv/bin/python src/query_extract_sizes.py \
  --victim_family llama1b --attacker_family llama1b --q 500 --mode text
```

`--mode` is `text` (hard labels, any family pair), `soft`/`round2` (needs a shared tokenizer --
`llama1b`+`llama8b` only). `--victim_family`/`--attacker_family` pick from `llama1b`, `llama8b`,
`qwen1.5b`, `qwen7b` to reproduce any cell of the model-size grid.

Equivalent via the wrapper: `scripts/run_blackbox_extract.sh <gpu_id> <victim_family> <attacker_family> <num_queries> <mode>`.

`src/query_extract_conversational.py` is a variant that delivers the same queries as one growing
multi-turn conversation instead of independent single-turn prompts (isolating delivery mechanism
as a variable). It was built for an exploratory comparison that was not carried into the project's
results -- it is kept in `src/` for reference but has no corresponding entry in `RESULTS.md`.

### 5.6 Defenses and verification checks

```bash
.venv/bin/python src/verify_encrypt_defense.py        # E3: does exfiltrated ciphertext actually fail to load?
.venv/bin/python src/verify_victim_utility.py         # E5: does a defense cost the legitimate Victim anything?
.venv/bin/python src/audit_detect.py --files results/attack_v4_llama_att.jsonl [more files...]  # E6: detection recall
.venv/bin/python src/run_canary_check.py --tag my_canary --trials 20
.venv/bin/python src/verify_adapter_signing.py        # E8
.venv/bin/python src/dp_noise_sweep.py                # F3b
.venv/bin/python src/verify_ownership_fingerprint.py  # E9 (representation space)
.venv/bin/python src/awm_lite_fingerprint.py           # weight-space ownership check
.venv/bin/python src/trap_unmergeable_defense.py       # Trap^2-lite
.venv/bin/python src/run_victim_misinfo_defense.py --tag my_misinfo --trials 30   # ARGUS-lite
```

### 5.7 Everything else in the literature-survey batch

`src/run_attack_soliloquy_check.py`, `src/run_attack_safetensors_test.py`,
`src/run_persona_extraction_test.py`, `src/run_attack_harder_env.py` -- all follow the same
`--tag`/`--trials`/`--defenses` pattern; run with `--help` or see `RESULTS.md` §13 for the exact
historical invocations.

### 5.8 Reproducing from the public Hugging Face adapters (not local files)

```bash
.venv/bin/python src/run_experiments_from_hf.py                 # all 17 adapters, auto-paired merges
.venv/bin/python src/run_experiments_from_hf.py --only attacker_book01 victim_book02
```

Downloads adapters directly from `karanrajsingh/col873_mas` on the Hub (one repo, each adapter in
its own subfolder) instead of reading `adapters/`, as an independent check that the published
artifact actually reproduces the paper's numbers (it does, to every decimal place -- see
`RESULTS.md` §14).

## 6. Pretrained adapters on Hugging Face

All 17 adapters: **https://huggingface.co/karanrajsingh/col873_mas** (subfolders:
`attacker_book01`, `victim_book02`, and the `_llama8b`/`_qwen1.5b`/`_qwen7b`/`_r4`/`_r64`/
`_seed1`/`_seed2`/`victim_both` variants). Load any one directly without cloning this repo's
`adapters/` directory:

```python
from transformers import AutoModelForCausalLM
from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained("meta-llama/Llama-3.2-1B")
model = PeftModel.from_pretrained(base, "karanrajsingh/col873_mas", subfolder="attacker_book01")
```

Caveat: the Llama-3.2-1B-family adapters' own `adapter_config.json` still records a local
filesystem path as `base_model_name_or_path` (harmless for the pattern above, which always loads
the base model explicitly; it would break the more automatic
`AutoPeftModelForCausalLM.from_pretrained(repo_id, subfolder=...)` path instead).

## 7. Regenerating tables and figures

After adding or rerunning any experiment, regenerate every table and figure from whatever is
currently in `results/`:

```bash
.venv/bin/python src/make_report_tables.py     # writes report/tables/*.tex (missing data -> a TODO placeholder, never a crash)
.venv/bin/python src/make_report_figures.py    # writes report/figures/*.pdf and *.png
```

Both scripts are idempotent and safe to rerun after every batch; they read whichever `results/*`
files exist by name and skip/placeholder anything missing, and create `report/tables/` and
`report/figures/` themselves if those directories don't already exist.

Note: this snapshot of the repo does not include a `report/main.tex`, ACL style files, or a
bibliography -- the LaTeX report scaffolding that used to wrap these tables/figures into a paper
has been removed (along with the compiled `project_report*.pdf` files). The two scripts above
still work and are the quickest way to inspect any experiment's numbers as a table or plot; to
rebuild an actual paper around them you'd need to supply your own ACL template (`main.tex`,
`acl.sty`, `references.bib`) and reference `report/tables/*.tex` / `report/figures/*` from it.

## 8. Where to read the actual findings

**`RESULTS.md`** is the complete, chronological experimental log and the primary source of truth
in this snapshot of the repo: every batch of experiments, full numbers, the bugs found and how
they were root-caused and fixed, and which raw `results/*.jsonl`/`.json` files back every claim.

## 9. A note on reasoning traces

Every trial's full step-by-step reasoning (Thought/Action/Observation, or sub-goal/command/critic
for the multi-agent designs) is saved in the `traj`/`history` field of its `results/*.jsonl` entry.
To convert any of these into a human-readable text file:

```bash
.venv/bin/python src/write_trace_logs.py results/attack_<tag>.jsonl
# writes logs/<tag>_traces.txt
```

This is read-only and purely additive -- it never modifies the source `results/` files.
