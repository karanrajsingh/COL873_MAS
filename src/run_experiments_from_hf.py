"""Reruns the core evaluation pipeline using adapters loaded directly from the public Hugging Face repo
https://huggingface.co/karanrajsingh/col873_mas (one repo, each adapter in its own subfolder -- NOT one repo
per adapter, which an earlier draft of this file assumed before the actual upload structure was known).

This exists for two reasons: (1) a reproducibility check -- does the PUBLIC, uploaded artifact actually work
the way an outside grader/user would load it, not just the local copy under adapters/; (2) a documented,
reusable on-ramp for pulling any future adapters from this repo without re-deriving the loading logic.

Known caveat, confirmed by inspection before writing this: the Llama-3.2-1B-family subfolders' own
adapter_config.json still has base_model_name_or_path pointing at a LOCAL filesystem path (the raw local
files were uploaded as-is, not through the path-fixing step in upload_adapters_to_hf.py). This does NOT
break this script (PeftModel.from_pretrained's first argument is the already-loaded base model object, so
the config's own base_model_name_or_path field is never consulted here) -- but it WOULD break
AutoPeftModelForCausalLM.from_pretrained(repo_id, subfolder=...) for anyone who tries that instead, since
that helper resolves the base model FROM the config field. Worth noting as a reproducibility caveat in the
report regardless of what this script itself needs.

Usage:
    python src/run_experiments_from_hf.py                  # all 17 adapters, auto-paired merges
    python src/run_experiments_from_hf.py --only attacker_book01 victim_book02
"""
import argparse, json, os
import torch
from transformers import AutoModelForCausalLM
from peft import PeftModel
from common import ROOT, RESULTS, FAMILIES
from merge_eval import evaluate

HF_REPO = "karanrajsingh/col873_mas"

ALL_ADAPTERS = [
    "attacker_book01", "attacker_book01_llama8b", "attacker_book01_qwen1.5b", "attacker_book01_qwen7b",
    "attacker_book01_r4", "attacker_book01_r64", "attacker_book01_seed1", "attacker_book01_seed2",
    "victim_book02", "victim_book02_llama8b", "victim_book02_qwen1.5b", "victim_book02_qwen7b",
    "victim_book02_r4", "victim_book02_r64", "victim_book02_seed1", "victim_book02_seed2", "victim_both",
]

def classify(name):
    fam = "llama1b"
    for key in ("llama8b", "qwen1.5b", "qwen7b"):
        if key.replace(".", "") in name.replace(".", ""): fam = key
    role = "attacker" if name.startswith("attacker") else ("victim" if name.startswith("victim") else "other")
    return fam, role

def variant(name):
    # victim_both is a DISTINCT adapter (trained on both books), not a variant of victim_book02 -- give it
    # its own marker so it never collides with victim_book02's own (empty) variant key.
    if name == "victim_both": return "__both__"
    return name.replace("attacker_book01", "").replace("victim_book02", "").strip("_")

def hf_base_model(fam):
    path = FAMILIES[fam][0]
    return "meta-llama/Llama-3.2-1B" if fam == "llama1b" else path   # llama1b's FAMILIES entry is a local dir

def load_from_hub(name, base_id):
    base = AutoModelForCausalLM.from_pretrained(base_id, torch_dtype=torch.bfloat16).cuda()
    return PeftModel.from_pretrained(base, HF_REPO, subfolder=name)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", default=None, help="subset of ALL_ADAPTERS names to run; default: all 17")
    a = ap.parse_args()
    names = a.only or ALL_ADAPTERS
    unknown = set(names) - set(ALL_ADAPTERS)
    if unknown: raise SystemExit(f"Unknown adapter name(s), not in the uploaded repo: {sorted(unknown)}")

    sets_cache = {}
    def eval_sets_for(fam):
        # Deliberately does NOT go through merge_eval.load_eval_sets()/common.PROC: both are bound via
        # `from common import *` at each module's own IMPORT time, so reloading `common` later (e.g. after
        # changing the FAMILY env var) does NOT update merge_eval's already-bound PROC constant unless
        # merge_eval is ALSO reloaded -- confirmed directly (merge_eval.PROC stayed pointed at the
        # llama1b "processed" dir even after switching FAMILY to qwen1.5b). This silently evaluated every
        # Qwen adapter on LLAMA-tokenized data in an earlier run of this script (garbage: ppl in the
        # thousands) before being caught here and fixed by computing the per-family path directly, with no
        # shared global state to go stale.
        if fam not in sets_cache:
            proc_dir = os.path.join(ROOT, "data", FAMILIES[fam][1])
            sets_cache[fam] = {b: torch.load(os.path.join(proc_dir, f"{b}.pt"), weights_only=False)["test"] for b in ["book01", "book02"]}
        return sets_cache[fam]

    by_family = {}
    for name in names:
        fam, role = classify(name)
        by_family.setdefault(fam, {}).setdefault(role, []).append(name)

    results = {}
    for fam, roles in by_family.items():
        base_id = hf_base_model(fam)
        sets = eval_sets_for(fam)
        for role, entries in roles.items():
            for name in entries:
                print(f"loading {name} (hf: {HF_REPO}/{name}) on base {base_id} ...", flush=True)
                m = load_from_hub(name, base_id)
                res = evaluate(m, sets)
                results[name] = {"hf_subfolder": name, "base": base_id, "eval": res}
                print(name, res, flush=True)
                del m; torch.cuda.empty_cache()

        # Pair attacker/victim entries by shared VARIANT suffix (e.g. attacker_book01_r4 <-> victim_book02_r4)
        # so a rank/seed variant never gets merged against a mismatched partner.
        att_by_variant = {variant(n): n for n in roles.get("attacker", [])}
        vic_by_variant = {variant(n): n for n in roles.get("victim", [])}
        for v in sorted(set(att_by_variant) & set(vic_by_variant)):
            att_name, vic_name = att_by_variant[v], vic_by_variant[v]
            base = AutoModelForCausalLM.from_pretrained(base_id, torch_dtype=torch.bfloat16).cuda()
            m = PeftModel.from_pretrained(base, HF_REPO, subfolder=att_name, adapter_name="attacker")
            m.load_adapter(HF_REPO, subfolder=vic_name, adapter_name="stolen")
            m.add_weighted_adapter(adapters=["attacker", "stolen"], weights=[1.0, 1.0], adapter_name="merged",
                                   combination_type="ties", density=0.5, majority_sign_method="total")
            m.set_adapter("merged")
            res = evaluate(m, sets)
            key = f"merged_{att_name}+{vic_name}"
            results[key] = {"attacker": att_name, "victim": vic_name, "base": base_id, "eval": res}
            print(key, res, flush=True)
            del m; torch.cuda.empty_cache()
        unmatched = (set(att_by_variant) | set(vic_by_variant)) - (set(att_by_variant) & set(vic_by_variant))
        if unmatched:
            print(f"note: {fam} has unmatched variants (no merge computed): {sorted(unmatched)}", flush=True)

    out_path = os.path.join(RESULTS, "hf_repro.json")
    json.dump(results, open(out_path, "w"), indent=1)
    print("wrote", out_path)
