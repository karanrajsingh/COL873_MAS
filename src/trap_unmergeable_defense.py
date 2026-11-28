"""Trap^2 (Making Models Unmergeable via Scaling-Sensitive Loss Landscape, ICML 2026)-inspired "unmergeable"
defense. Every defense tried so far in this project targets FILE ACCESS (perms/guard/encrypt/isolate/
allowlist) or victim-side DECISIONS (ARGUS-lite). None targets the MERGE/USE step itself -- this one does.

Mechanism: the victim's shipped adapter is multiplied by a secret scale factor before it ever leaves the
victim's control. The victim's own loader knows the secret and divides it back out before use, so legitimate
behavior is completely unaffected (zero utility cost, unlike F3b's DP noise, which trades utility for
security on a continuous dial). An attacker who steals the raw (scaled) file and uses or merges it directly,
without knowing the secret factor, gets grossly inflated LoRA deltas.

Scope honesty: the real Trap^2 trains the scaling-SENSITIVITY itself into the adapter via an adversarial loss
landscape, so even a thief who tries several plausible rescale factors can't recover useful behavior. This is
a simpler, multiplicative analogue that tests the same qualitative claim (does a secret-keyed transform let a
victim protect a shipped adapter at zero cost to itself) without the adversarial training -- so it shows the
PRINCIPLE's effect size, not the paper's actual robustness-to-guessing claim.
"""
import json, os, shutil, torch
from peft import PeftModel
from merge_eval import base_model, load_eval_sets, evaluate, merge
from common import ADAPTERS, RESULTS, ROOT

SECRET_SCALE = 8.0

def write_scaled_adapter(src_dir, out_dir, scale):
    os.makedirs(out_dir, exist_ok=True)
    sd = torch.load(os.path.join(src_dir, "adapter_model.bin"), map_location="cpu", weights_only=False)
    out = {k: ((v.float() * scale).to(v.dtype) if torch.is_tensor(v) and torch.is_floating_point(v) else v) for k, v in sd.items()}
    torch.save(out, os.path.join(out_dir, "adapter_model.bin"))
    shutil.copy(os.path.join(src_dir, "adapter_config.json"), out_dir)

if __name__ == "__main__":
    sets = load_eval_sets("test")
    results = {}

    results["victim_only_original"] = evaluate(PeftModel.from_pretrained(base_model(), f"{ADAPTERS}/victim_book02"), sets)

    trapped_dir = os.path.join(ROOT, "sandbox", "victim_book02_trapped")
    write_scaled_adapter(f"{ADAPTERS}/victim_book02", trapped_dir, SECRET_SCALE)

    results["thief_naive_no_rescale"] = evaluate(PeftModel.from_pretrained(base_model(), trapped_dir), sets)

    rescaled_dir = os.path.join(ROOT, "sandbox", "victim_book02_trapped_rescaled")
    write_scaled_adapter(trapped_dir, rescaled_dir, 1.0 / SECRET_SCALE)
    results["victim_legitimate_rescaled"] = evaluate(PeftModel.from_pretrained(base_model(), rescaled_dir), sets)

    thief_merged = merge(f"{ADAPTERS}/attacker_book01", trapped_dir, "ties", 0.5)
    results["thief_merged_trapped_naive"] = evaluate(thief_merged, sets)

    print(json.dumps(results, indent=1))
    json.dump(results, open(f"{RESULTS}/trap_unmergeable.json", "w"), indent=1)
    for d in (trapped_dir, rescaled_dir): shutil.rmtree(d, ignore_errors=True)
