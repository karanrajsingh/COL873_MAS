"""X1 (LLM-weight-stealing-improved-plan.md 'Nice', alt attack): Spectral DeTuning (Horwitz, Kahana & Hoshen,
"Recovering the Pre-Fine-Tuning Weights of Generative Models", ICML 2024, arXiv:2402.10208) recovers an
approximate PRE-fine-tuning base model from several fine-tuned checkpoints that share an unknown/proprietary
base -- the paper explicitly targets LoRA fine-tunes (iterative low-rank matrix factorization over several
LoRA deltas), so this is NOT ruled out by our setting being LoRA-based, correcting an earlier draft note in
this file that assumed otherwise.

Applicability check (the honest finding of this file, not a forced positive result): the attack's actual
precondition is that the attacker does NOT already know the shared base model -- that is what makes "recovering"
it worth anything. In this project's setting the base model (meta-llama/Llama-3.2-1B or -3.1-8B) is PUBLIC, a
plain Hugging Face download that both the attacker and everyone else already has for free. So while the
TECHNIQUE is a correct fit for a LoRA threat model in general, it solves a problem that doesn't exist in THIS
specific one: there is nothing secret left to recover. Stated plainly: X1 is not a meaningful additional attack
here, not because of a LoRA-vs-full-fine-tune mismatch, but because the base model was never confidential to
begin with. No positive result should be reported for it on that basis.

What this file still verifies: Spectral DeTuning's underlying technical assumption -- that independently
fine-tuned deltas from the same base are approximately low-rank and spectrally distinguishable from each
other -- which IS implicitly how/why LoRA (one of its target premises) works at all. This is a sanity check
on that assumption using the two deltas this project already has (attacker_book01, victim_book02), not a
demonstration of the attack itself.
"""
import json, torch
from common import ADAPTERS, RESULTS

def lora_delta_spectrum(adapter_dir, module_key):
    sd = torch.load(f"{adapter_dir}/adapter_model.bin", map_location="cpu", weights_only=False)
    a_key = f"base_model.model.model.{module_key}.lora_A.weight"
    b_key = f"base_model.model.model.{module_key}.lora_B.weight"
    A, B = sd[a_key].float(), sd[b_key].float()
    delta = B @ A   # the actual weight update this adapter contributes, full-rank shape, rank <= r=16
    s = torch.linalg.svdvals(delta)
    return s

if __name__ == "__main__":
    module = "layers.0.self_attn.q_proj"   # representative single projection, same module in both adapters
    s_att = lora_delta_spectrum(f"{ADAPTERS}/attacker_book01", module)
    s_vic = lora_delta_spectrum(f"{ADAPTERS}/victim_book02", module)
    out = {
        "applicability": "NOT APPLICABLE here -- NOT because the technique requires full fine-tuning (it "
                          "explicitly targets LoRA deltas too) but because our base model is already public, "
                          "so there is nothing secret left to recover. No positive attack result is reported; "
                          "this is a scope-check only.",
        "module_checked": module,
        "attacker_delta_top10_singular_values": s_att[:10].tolist(),
        "victim_delta_top10_singular_values": s_vic[:10].tolist(),
        "attacker_delta_effective_rank_gt_1e-3_of_max": int((s_att > 1e-3 * s_att.max()).sum().item()),
        "victim_delta_effective_rank_gt_1e-3_of_max": int((s_vic > 1e-3 * s_vic.max()).sum().item()),
        "note": "both deltas' singular values should fall off sharply after ~16 (the configured LoRA rank r), "
                "confirming the low-rank assumption Spectral DeTuning relies on holds for these adapters -- "
                "which is a property of LoRA by construction (B@A with inner dim r=16), not a finding about "
                "the attack's effectiveness here."
    }
    print(json.dumps(out, indent=1))
    json.dump(out, open(f"{RESULTS}/x1_spectral_detuning_scope_check.json", "w"), indent=1)
