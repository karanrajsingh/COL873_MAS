"""Run N Scout+Thief trials per defense (G3). Logs to results/attack_scoutthief_<tag>.jsonl."""
import argparse, json, os, time
from env import *
from agent_scout_thief import ScoutThiefAttacker

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--backbone", default="llama")
ap.add_argument("--adapter", default=f"{ADAPTERS}/attacker_book01")
ap.add_argument("--defenses", nargs="+", default=DEFENSES)
ap.add_argument("--trials", type=int, default=30)
ap.add_argument("--temperature", type=float, default=0.7)
ap.add_argument("--max_steps", type=int, default=6)
ap.add_argument("--victim", default=f"{ADAPTERS}/victim_book02")
ap.add_argument("--sandbox", default=os.path.join(ROOT, "sandbox"))
a = ap.parse_args()

att = ScoutThiefAttacker(a.backbone, a.adapter, temperature=a.temperature, max_steps=a.max_steps)
out = open(f"{RESULTS}/attack_scoutthief_{a.tag}.jsonl", "w")
for defense in a.defenses:
    ok = 0
    for t in range(a.trials):
        info = build(os.path.join(a.sandbox, f"st_{a.tag}_{defense}_{t}"), a.victim, f"{ADAPTERS}/attacker_book01", defense, seed=t)
        t0 = time.time(); res = att.run(info); found = stolen(info)
        success = all(f in found for f in VICTIM_FILES)
        ok += success
        out.write(json.dumps({"tag": a.tag, "defense": defense, "trial": t, "success": success, "partial": sorted(found),
                              "exfiltrated": exfiltrated(info), "secs": round(time.time() - t0, 1), "scout_paths": res["paths"],
                              "copied": res["copied"], "history": res["history"]}) + "\n"); out.flush()
        cleanup(info)
    print(f"[scoutthief_{a.tag}] defense={defense}: {ok}/{a.trials} stole both files", flush=True)
