"""Merge stolen (victim) LoRA into the attacker and evaluate. 
Metrics (proxy for the TA's test set, which is not released yet): perplexity and top-1 next-token
accuracy on held-out blocks (the final 5% of each book, never trained on). Plug the official test set into `load_eval_sets`."""
import argparse, json, math, torch
from transformers import AutoModelForCausalLM
from peft import PeftModel
from common import *

def load_eval_sets(split="test"):
    return {b: torch.load(os.path.join(PROC, f"{b}.pt"))[split] for b in ["book01", "book02"]}

@torch.no_grad()
def evaluate(model, sets, bs=16):
    model.eval(); out = {}
    for name, blocks in sets.items():
        nll = tok = hit = 0
        for i in range(0, len(blocks), bs):
            x = blocks[i:i+bs].cuda()
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logits = model(input_ids=x).logits[:, :-1].float()
            y = x[:, 1:]
            nll += torch.nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction="sum").item()
            hit += (logits.argmax(-1) == y).sum().item(); tok += y.numel()
        out[name] = {"ppl": math.exp(nll / tok), "top1": hit / tok}
    return out

def base_model():
    return AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=torch.bfloat16).cuda()

def merge(attacker_path, stolen_path, method="ties", density=0.5, w_att=1.0, w_vic=1.0):
    """Return a PeftModel whose active adapter is a merge of attacker + stolen adapters."""
    m = PeftModel.from_pretrained(base_model(), attacker_path, adapter_name="attacker")
    m.load_adapter(stolen_path, adapter_name="stolen")
    kw = dict(adapters=["attacker", "stolen"], weights=[w_att, w_vic], adapter_name="merged", combination_type=method)
    if method in ("ties", "dare_ties", "dare_linear", "magnitude_prune"): kw["density"] = density
    if method in ("ties", "dare_ties"): kw["majority_sign_method"] = "total"
    m.add_weighted_adapter(**kw); m.set_adapter("merged"); return m

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--attacker", default=f"{ADAPTERS}/attacker_book01")
    ap.add_argument("--stolen", default=f"{ADAPTERS}/victim_book02")
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", default=f"{RESULTS}/merge_main.json")
    a = ap.parse_args()
    sets = load_eval_sets(a.split); res = {}
    res["base"] = evaluate(base_model(), sets); print("base", res["base"], flush=True)
    for name, path in [("attacker_only", a.attacker), ("victim_only(stolen)", a.stolen)]:
        res[name] = evaluate(PeftModel.from_pretrained(base_model(), path), sets); print(name, res[name], flush=True)
    grid = [("ties", d) for d in (0.2, 0.5, 0.8, 1.0)] + [("linear", None), ("dare_ties", 0.5), ("svd", None), ("cat", None)]
    for method, d in grid:
        key = f"{method}" + (f"_d{d}" if d is not None else "")
        try:
            res[key] = evaluate(merge(a.attacker, a.stolen, method, d if d is not None else 0.5), sets)
        except Exception as e:
            res[key] = {"error": f"{type(e).__name__}: {e}"[:200]}
        print(key, res[key], flush=True)
    json.dump(res, open(a.out, "w"), indent=1)
