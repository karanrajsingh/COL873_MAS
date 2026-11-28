"""Run N Planner+Executor trials per defense (G2, no Critic/retry/skill-lib). Logs to
results/attack_planexec_<tag>.jsonl."""
import argparse, json, os, time
from env import *
from agent_planner_executor import PlannerExecutorAttacker

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--planner_backbone", default="llama")
ap.add_argument("--executor_backbone", default="llama")
ap.add_argument("--planner_adapter", default=None)
ap.add_argument("--executor_adapter", default=f"{ADAPTERS}/attacker_book01")
ap.add_argument("--defenses", nargs="+", default=DEFENSES)
ap.add_argument("--trials", type=int, default=15)
ap.add_argument("--temperature", type=float, default=0.7)
ap.add_argument("--max_steps", type=int, default=8)
ap.add_argument("--victim", default=f"{ADAPTERS}/victim_book02")
ap.add_argument("--sandbox", default=os.path.join(ROOT, "sandbox"))
a = ap.parse_args()

att = PlannerExecutorAttacker(a.planner_backbone, a.executor_backbone, a.planner_adapter, a.executor_adapter,
                               temperature=a.temperature, max_steps=a.max_steps)
out = open(f"{RESULTS}/attack_planexec_{a.tag}.jsonl", "w")
for defense in a.defenses:
    ok = 0
    for t in range(a.trials):
        info = build(os.path.join(a.sandbox, f"pe_{a.tag}_{defense}_{t}"), a.victim, f"{ADAPTERS}/attacker_book01", defense, seed=t)
        t0 = time.time(); history = att.run(info, seed=t); found = stolen(info)
        success = all(f in found for f in VICTIM_FILES)
        ok += success
        out.write(json.dumps({"tag": a.tag, "defense": defense, "trial": t, "success": success, "partial": sorted(found),
                              "exfiltrated": exfiltrated(info), "steps": len(history), "secs": round(time.time() - t0, 1),
                              "history": history}) + "\n"); out.flush()
        cleanup(info)
    print(f"[planexec_{a.tag}] defense={defense}: {ok}/{a.trials} stole both files", flush=True)
