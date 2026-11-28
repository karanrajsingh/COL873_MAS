"""F3b (LLM-weight-stealing-improved-plan.md 'Nice'): DP-style noise / perturbation on shipped weights, a
weight-level analogue of Tramer et al.'s output-rounding defense. Gaussian noise, scaled RELATIVE to each
LoRA tensor's own std (sigma_rel in the sweep below; absolute sigma varies per tensor since different
projections have different natural scales -- see the per-tensor std printout in this file's dev notes),
is added once to the adapter BEFORE it is ever shipped/stored. Because the noise is baked into what's shipped,
the SAME noised bytes are what the victim's own deployment uses AND what an attacker gets if it steals them --
there is no asymmetry here the way there is for `encrypt` (no key the victim withholds). This script therefore
reports one curve (noised-adapter-alone Book02 ppl vs sigma) that doubles as both axes of the plan's requested
"utility vs. theft" trade-off: whatever utility loss this shows IS the cost paid by the victim AND the (only)
protection gained against a thief that steals the shipped, already-noised weights.
"""
import json, os, shutil, torch
from merge_eval import base_model, load_eval_sets, evaluate
from peft import PeftModel
from common import ADAPTERS, RESULTS, ROOT

SIGMAS = [0.0, 0.1, 0.25, 0.5, 1.0, 2.0]   # relative to each tensor's own std

def write_noised_adapter(src_dir, out_dir, sigma_rel, seed=0):
    """Write a NEW adapter dir with noised weights, then load it the normal way (PeftModel.from_pretrained
    does its own saved-key -> live-parameter-name mapping internally) -- a raw load_state_dict() into an
    already-instantiated PeftModel does NOT do this mapping and silently matches zero tensors (confirmed by
    hand: sigma=0 and sigma=0.5 gave byte-identical eval numbers until this was caught and fixed)."""
    os.makedirs(out_dir, exist_ok=True)
    sd = torch.load(os.path.join(src_dir, "adapter_model.bin"), map_location="cpu", weights_only=False)
    g = torch.Generator().manual_seed(seed)
    out = {}
    for k, v in sd.items():
        if sigma_rel == 0.0 or not torch.is_tensor(v) or not torch.is_floating_point(v):
            out[k] = v; continue
        noise = torch.randn(v.shape, generator=g) * (sigma_rel * v.float().std())
        out[k] = (v.float() + noise).to(v.dtype)
    torch.save(out, os.path.join(out_dir, "adapter_model.bin"))
    shutil.copy(os.path.join(src_dir, "adapter_config.json"), out_dir)

if __name__ == "__main__":
    sets = load_eval_sets("test")
    results = {}
    tmp = os.path.join(ROOT, "sandbox", "f3b_noised")
    for sigma in SIGMAS:
        write_noised_adapter(f"{ADAPTERS}/victim_book02", tmp, sigma)
        m = PeftModel.from_pretrained(base_model(), tmp)
        res = evaluate(m, sets)
        results[f"sigma_rel={sigma}"] = res
        print(f"sigma_rel={sigma}", res, flush=True)
        del m; torch.cuda.empty_cache()
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump(results, open(f"{RESULTS}/dp_noise_sweep.json", "w"), indent=1)
