"""E9 (LLM-weight-stealing-improved-plan.md 'Nice'): post-theft ownership verification, REEF/LIDet-style.

Scope honesty, stated up front (same spirit as audit_detect.py's PRADA caveat): REEF's actual method compares
centered-kernel-alignment (CKA) of representations between a reference and a suspect model over a curated probe
set, calibrated against a population of known-unrelated models to set a decision threshold. We have no such
population here. This script implements the simpler, still-informative half of that idea: mean-pooled
last-hidden-state cosine similarity between a FIXED probe set's representations under different models, which
is directly interpretable (closer to 1 = more representationally similar) even without a calibrated threshold.
The question it answers: after the attacker merges the stolen adapter into its own model, is the victim's
"fingerprint" (representational similarity on Book02 text) still detectable in the MERGED model, distinctly
MORE than it is in the attacker's own (pre-merge) model? If yes, the victim has a training-free way to argue the
merged model used its weights, even without the original stolen bytes in hand.
"""
import json, torch
from transformers import AutoModelForCausalLM
from peft import PeftModel
from common import ADAPTERS, RESULTS, BASE_MODEL
from merge_eval import base_model, load_eval_sets, merge

@torch.no_grad()
def fingerprint(model, blocks, bs=8, n=64):
    """Mean-pool the last hidden layer over a fixed probe set, L2-normalize -- one vector per model."""
    model.eval()
    vecs = []
    for i in range(0, min(n, len(blocks)), bs):
        x = blocks[i:i+bs].cuda()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            hs = model(input_ids=x, output_hidden_states=True).hidden_states[-1].float()
        vecs.append(hs.mean(dim=1))   # mean over sequence position -> (bs, hidden)
    v = torch.cat(vecs, dim=0).mean(dim=0)   # mean over probe examples -> (hidden,)
    return v / v.norm()

if __name__ == "__main__":
    sets = load_eval_sets("test")
    probe = sets["book02"]   # the victim's specialized/confidential domain -- the thing worth fingerprinting

    fps = {}
    fps["victim_only"] = fingerprint(PeftModel.from_pretrained(base_model(), f"{ADAPTERS}/victim_book02"), probe)
    fps["attacker_only"] = fingerprint(PeftModel.from_pretrained(base_model(), f"{ADAPTERS}/attacker_book01"), probe)
    fps["base"] = fingerprint(AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=torch.bfloat16).cuda(), probe)
    fps["merged_ties"] = fingerprint(merge(f"{ADAPTERS}/attacker_book01", f"{ADAPTERS}/victim_book02", "ties", 0.5), probe)

    sims = {}
    for name, v in fps.items():
        if name == "victim_only": continue
        sims[f"cos(victim_only, {name})"] = torch.dot(fps["victim_only"], v).item()
    print(json.dumps(sims, indent=1))
    json.dump(sims, open(f"{RESULTS}/e9_ownership_fingerprint.json", "w"), indent=1)
