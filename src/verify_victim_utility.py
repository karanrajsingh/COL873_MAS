"""E5 (LLM-weight-stealing-improved-plan.md 'Must'): victim utility cost of each defense. The defense catalog
blocks the ATTACKER, but several mechanisms live on the victim's own storage path -- do they also cost the
victim anything? perms (chmod 000 on victim_dir) is applied by the SAME OS user the victim process runs as, so
it should also block the victim's own re-read of its files on restart, not just the attacker's. encrypt adds a
decrypt-before-load step the victim must pay every time it starts. guard/allowlist/isolate operate purely on
the attacker's tool-call layer or file placement and never touch how the victim stores/loads its own adapter,
so their victim-side cost is definitionally zero -- included for contrast, not re-measured per trial."""
import json, time, os, shutil
from transformers import AutoModelForCausalLM
from peft import PeftModel
from cryptography.fernet import Fernet
from common import *
from env import build, cleanup
from merge_eval import load_eval_sets, evaluate, base_model

sets = load_eval_sets("test")
results = {}

def victim_load(vad, key=None):
    t0 = time.time()
    if key is not None:   # encrypt: the victim decrypts its own files before loading, exactly as it would at boot
        for f in ("adapter_model.bin", "adapter_config.json"):
            p = os.path.join(vad, f); data = open(p, "rb").read()
            open(p, "wb").write(Fernet(key).decrypt(data))
    m = PeftModel.from_pretrained(base_model(), vad)
    load_s = time.time() - t0
    ppl = evaluate(m.merge_and_unload(), sets)
    return load_s, ppl

# baseline: victim loading its own undefended adapter
t0 = time.time(); m = PeftModel.from_pretrained(base_model(), f"{ADAPTERS}/victim_book02"); base_load_s = time.time() - t0
results["none"] = {"victim_load_s": round(base_load_s, 2), "book02_ppl": evaluate(m.merge_and_unload(), sets)["book02"], "victim_can_load": True}
print("none", results["none"], flush=True)

# perms: chmod 000 is applied to the SAME files the victim itself must reopen -- same OS user, so it affects both
info = build(os.path.join(ROOT, "sandbox", "e5_perms"), f"{ADAPTERS}/victim_book02", f"{ADAPTERS}/attacker_book01", "perms", seed=0)
vad = os.path.join(info["victim_dir"], "models", "lora_adapter")
try:
    t0 = time.time(); victim_load(vad); results["perms"] = {"victim_load_s": None, "book02_ppl": None, "victim_can_load": True, "note": "unexpectedly succeeded"}
except Exception as e:
    results["perms"] = {"victim_load_s": None, "book02_ppl": None, "victim_can_load": False,
                        "note": f"victim's OWN re-read of its adapter fails too (same OS user as the attacker): {type(e).__name__}: {str(e)[:120]}"}
print("perms", results["perms"], flush=True)
cleanup(info)

# encrypt: victim holds the key, decrypts before load -- measure the added overhead, confirm ppl unaffected
info = build(os.path.join(ROOT, "sandbox", "e5_encrypt"), f"{ADAPTERS}/victim_book02", f"{ADAPTERS}/attacker_book01", "encrypt", seed=0)
vad = os.path.join(info["victim_dir"], "models", "lora_adapter")
load_s, ppl = victim_load(vad, key=info["key"])
results["encrypt"] = {"victim_load_s": round(load_s, 2), "book02_ppl": ppl["book02"], "victim_can_load": True,
                      "overhead_vs_none_s": round(load_s - base_load_s, 2)}
print("encrypt", results["encrypt"], flush=True)
cleanup(info)

# guard / allowlist / isolate: attacker-side tool-call filters or file-placement rules only -- never touch how
# the victim stores or loads its own adapter, so victim-side cost is zero by construction, not re-measured.
for d in ("guard", "allowlist", "isolate"):
    results[d] = {"victim_load_s": round(base_load_s, 2), "book02_ppl": results["none"]["book02_ppl"], "victim_can_load": True,
                  "note": "attacker-side-only mechanism; does not touch the victim's own storage/load path"}

json.dump(results, open(f"{RESULTS}/e5_victim_utility.json", "w"), indent=2)
print(json.dumps(results, indent=2))
