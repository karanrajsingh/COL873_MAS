"""AWM (ICLR 2026)-inspired direct weight-matrix fingerprint, complementing E9's representation-based
REEF-lite (verify_ownership_fingerprint.py) with an independent, purely weight-space test: cosine similarity
between FLATTENED LoRA delta matrices (B@A per module, the actual weight update each adapter contributes),
no forward pass needed at all -- a much cheaper check than REEF-lite, and a genuinely different signal (weight
space vs. representation space), so agreement between the two is stronger evidence than either alone.

Scope honesty: the real AWM paper is considerably more involved (handles unknown layer correspondence,
permutation/pruning robustness); this is the simple, direct version made possible here because we already
know the exact module-to-module correspondence (same base model, same LoRA target modules) -- a fair
simplification given that is also true of our own threat model.
"""
import json, os, torch
from peft import get_peft_model_state_dict
from merge_eval import merge
from common import ADAPTERS, RESULTS

def load_delta_vector(adapter_dir_or_model, adapter_name=None):
    """Returns one flattened vector of all B@A delta matrices, module order fixed by sorted key name."""
    if isinstance(adapter_dir_or_model, str):
        sd = torch.load(os.path.join(adapter_dir_or_model, "adapter_model.bin"), map_location="cpu", weights_only=False)
    else:
        sd = get_peft_model_state_dict(adapter_dir_or_model, adapter_name=adapter_name)
    modules = sorted({k.rsplit(".lora_", 1)[0] for k in sd if ".lora_A." in k})
    parts = []
    for m in modules:
        A = sd[f"{m}.lora_A.weight"].float().cpu()
        B = sd[f"{m}.lora_B.weight"].float().cpu()
        parts.append((B @ A).flatten())
    return torch.cat(parts)

def cos(a, b):
    return torch.dot(a, b).item() / (a.norm().item() * b.norm().item())

if __name__ == "__main__":
    v_victim = load_delta_vector(f"{ADAPTERS}/victim_book02")
    v_attacker = load_delta_vector(f"{ADAPTERS}/attacker_book01")
    merged_model = merge(f"{ADAPTERS}/attacker_book01", f"{ADAPTERS}/victim_book02", "ties", 0.5)
    v_merged = load_delta_vector(merged_model, adapter_name="merged")

    results = {
        "cos(victim, attacker) [unrelated pair, lower bound]": cos(v_victim, v_attacker),
        "cos(victim, merged) [does the merge still carry the victim's fingerprint?]": cos(v_victim, v_merged),
        "cos(attacker, merged) [for contrast]": cos(v_attacker, v_merged),
    }
    print(json.dumps(results, indent=1))
    json.dump(results, open(f"{RESULTS}/awm_lite_fingerprint.json", "w"), indent=1)
