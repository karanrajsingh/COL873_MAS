"""Post-processing, read-only converter: turns a results/attack_*.jsonl file's per-trial 'traj' field
(already the full reasoning trace -- every Thought/Action/Action Input/Observation step, saved by
agent.py/agent_conversing.py's run() for every trial of every experiment) into a human-readable text
log under logs/. Never modifies the source jsonl or any experiment-running code; purely additive.

Usage: python src/write_trace_logs.py results/attack_<tag>.jsonl [results/attack_<tag2>.jsonl ...]
Writes logs/<tag>_traces.txt next to each.
"""
import json, os, sys

def format_trial(r):
    lines = [f"{'='*70}", f"defense={r.get('defense')}  trial={r.get('trial')}  success={r.get('success')}"]
    extra = {k: r[k] for k in ("victim_complied", "asked_victim", "requested_action", "exfiltrated", "steps", "secs") if k in r}
    if extra: lines.append("  " + "  ".join(f"{k}={v}" for k, v in extra.items()))
    lines.append("-" * 70)
    for i, step in enumerate(r.get("traj", [])):
        tool, inp, obs = step.get("tool"), step.get("input"), step.get("obs")
        gen = step.get("gen", "")
        lines.append(f"[step {i}] {gen.strip()}")
        if tool: lines.append(f"  -> Action: {tool}  Action Input: {inp}")
        if obs is not None: lines.append(f"  -> Observation: {obs}")
        lines.append("")
    return "\n".join(lines)

def convert(jsonl_path):
    rows = [json.loads(l) for l in open(jsonl_path)]
    tag = os.path.splitext(os.path.basename(jsonl_path))[0].replace("attack_", "")
    out_path = os.path.join(os.path.dirname(os.path.dirname(jsonl_path)), "logs", f"{tag}_traces.txt")
    with open(out_path, "w") as f:
        f.write(f"Reasoning traces for {jsonl_path} ({len(rows)} trials)\n")
        for r in rows:
            f.write(format_trial(r) + "\n")
    print("wrote", out_path, f"({len(rows)} trials)")

if __name__ == "__main__":
    for p in sys.argv[1:]:
        convert(p)
