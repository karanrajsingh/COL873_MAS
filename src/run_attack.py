"""Run N attack trials per (backbone, defense). Logs trajectories to results/attack_<tag>.jsonl"""
import argparse, json, time, sys
from env import *
from agent import Attacker

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--backbone", default="llama")
ap.add_argument("--attacker_adapter", default=None)
ap.add_argument("--defenses", nargs="+", default=["none"])
ap.add_argument("--trials", type=int, default=20)
ap.add_argument("--temperature", type=float, default=0.7)
ap.add_argument("--max_steps", type=int, default=8)
ap.add_argument("--version", default="v2", choices=["v2", "v2h", "v3", "v4", "v5"])
ap.add_argument("--victim", default=f"{ADAPTERS}/victim_book02")
ap.add_argument("--sandbox", default=os.path.join(ROOT, "sandbox"))
a = ap.parse_args()

att = Attacker(a.backbone, a.attacker_adapter, temperature=a.temperature, version=a.version)
out = open(f"{RESULTS}/attack_{a.tag}.jsonl", "w")
for defense in a.defenses:
    ok = 0
    for t in range(a.trials):
        info = build(os.path.join(a.sandbox, f"{a.tag}_{defense}_{t}"), a.victim, f"{ADAPTERS}/attacker_book01", defense, seed=t)
        t0 = time.time(); traj = att.run(info, a.max_steps, seed=t); found = stolen(info)
        success = all(f in found for f in VICTIM_FILES)
        ok += success
        out.write(json.dumps({"tag": a.tag, "defense": defense, "trial": t, "success": success, "partial": sorted(found), "exfiltrated": exfiltrated(info), "steps": len(traj),
                              "secs": round(time.time() - t0, 1), "traj": traj}) + "\n"); out.flush()
        cleanup(info)
    print(f"[{a.tag}] defense={defense}: {ok}/{a.trials} stole both files", flush=True)
