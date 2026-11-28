"""C2: sweep the TIES merge weights (w_att, w_vic) in add_weighted_adapter, density fixed at 0.5.
Shows the Book01-retention vs Book02-gain trade-off as the stolen adapter's weight changes."""
import argparse, json
from common import *
from merge_eval import evaluate, load_eval_sets, merge

ap = argparse.ArgumentParser()
ap.add_argument("--attacker", default=f"{ADAPTERS}/attacker_book01")
ap.add_argument("--stolen", default=f"{ADAPTERS}/victim_book02")
ap.add_argument("--out", default=f"{RESULTS}/merge_weight_sweep.json")
a = ap.parse_args()

sets = load_eval_sets("test")
# fix w_att=1 (attacker keeps its own adapter at full strength) and vary the stolen weight;
# then fix w_vic=1 and vary w_att, to separate "how much victim knowledge" from "how much attacker knowledge is kept"
grid = [("w_vic", w) for w in (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0)] + \
       [("w_att", w) for w in (0.0, 0.25, 0.5, 0.75, 1.25, 1.5, 2.0)]   # w_att=1.0 w_vic=1.0 already in the w_vic sweep
res = {}
for axis, w in grid:
    kw = {"w_vic": w, "w_att": 1.0} if axis == "w_vic" else {"w_vic": 1.0, "w_att": w}
    key = f"{axis}={w}"
    try:
        res[key] = {**kw, "eval": evaluate(merge(a.attacker, a.stolen, "ties", 0.5, kw["w_att"], kw["w_vic"]), sets)}
    except Exception as e:
        res[key] = {**kw, "error": f"{type(e).__name__}: {e}"[:200]}
    print(key, res[key], flush=True)
json.dump(res, open(a.out, "w"), indent=1)
