"""Merge stolen (victim) LoRA into the attacker and evaluate. 
Metrics (proxy for the TA's test set, which is not released yet): perplexity and top-1 next-token
accuracy on held-out blocks (the final 5% of each book, never trained on). Plug the official test set into `load_eval_sets`."""
import argparse, json, math, gc, torch
from transformers import AutoModelForCausalLM
from peft import PeftModel
from common import *

def load_eval_sets(split="test"):
    return {b: torch.load(os.path.join(PROC, f"{b}.pt"))[split] for b in ["book01", "book02"]}

@torch.no_grad()
def evaluate(model, sets, bs=None):
    bs = bs or EVAL_BS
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
    gc.collect(); torch.cuda.empty_cache()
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
    # C2b (LLM-weight-stealing-improved-plan.md 'Must'): linear/svd with weights=[1,1] is a config artifact --
    # add_weighted_adapter does NOT normalize by sum(weights) for these methods, so the combined delta overshoots
    # (effectively a 2x-magnitude update), which is why the original linear/svd rows showed inflated ppl (22-28)
    # that made TIES look artificially good by comparison. Keep the original w=[1,1] rows for the record (labelled
    # _w1_unnorm) and add the normalized w=[0.5,0.5] rows (_norm) as the fair comparison point against TIES/DARE,
    # which DO normalize internally via density/majority-sign.
    grid = [("ties", d) for d in (0.2, 0.5, 0.8, 1.0)] + [("dare_ties", 0.5), ("cat", None),
            ("linear", None, 1.0), ("linear", None, 0.5), ("svd", None, 1.0), ("svd", None, 0.5)]
    for entry in grid:
        method, d = entry[0], entry[1]
        w = entry[2] if len(entry) > 2 else 1.0
        suffix = ("_w1_unnorm" if w == 1.0 else "_norm") if method in ("linear", "svd") else ""
        key = f"{method}" + (f"_d{d}" if d is not None else "") + suffix
        try:
            res[key] = evaluate(merge(a.attacker, a.stolen, method, d if d is not None else 0.5, w_att=w, w_vic=w), sets)
        except Exception as e:
            res[key] = {"error": f"{type(e).__name__}: {e}"[:200]}
        print(key, res[key], flush=True)
    json.dump(res, open(a.out, "w"), indent=1)
