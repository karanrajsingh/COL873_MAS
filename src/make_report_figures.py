"""Regenerate report/figures/*.pdf from results/*.jsonl and results/*.json.
Run after each batch of experiments; writes a one-panel "data not yet available" placeholder PDF for
anything missing so the LaTeX build never breaks on a dangling \\includegraphics. Rerunnable/idempotent."""
import glob, json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
from metrics import wilson_ci
from common import ROOT, RESULTS

OUT = os.path.join(ROOT, "report", "figures")
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "axes.axisbelow": True, "grid.alpha": 0.3, "grid.linewidth": 0.5,
                     "savefig.bbox": "tight"})
COLORS = {"none": "#4C72B0", "perms": "#DD8452", "guard": "#55A868", "encrypt": "#C44E52", "isolate": "#8172B2"}
PALETTE = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B2", "#937860"]

def save(name):
    plt.savefig(os.path.join(OUT, f"{name}.pdf")); plt.close(); print("wrote", name)

def placeholder(name, what):
    fig, ax = plt.subplots(figsize=(4, 2.2)); ax.axis("off")
    ax.text(0.5, 0.5, f"TODO: {what}\n(data not yet available --\nrerun make_report_figures.py)",
            ha="center", va="center", fontsize=9, color="#888")
    save(name)

def grid_from_jsonl(path):
    if not os.path.exists(path): return None
    R = [json.loads(l) for l in open(path)]
    g = {}
    for r in R:
        d = g.setdefault(r["defense"], {"n": 0, "succ": 0, "exfil": 0})
        d["n"] += 1; d["succ"] += r["success"]; d["exfil"] += bool(r.get("exfiltrated"))
    return g

def bar_with_ci(ax, labels, rates_n, color=None, width=0.6, offset=0.0, label=None):
    """rates_n: list of (successes, n). Draws bars with Wilson 95% CI error bars."""
    xs = range(len(labels))
    vals, lo_err, hi_err = [], [], []
    for s, n in rates_n:
        p, lo, hi = wilson_ci(s, n); vals.append(100 * p); lo_err.append(100 * (p - lo)); hi_err.append(100 * (hi - p))
    ax.bar([x + offset for x in xs], vals, width=width, yerr=[lo_err, hi_err], capsize=3, color=color, label=label)
    return xs

DEFS = ["none", "perms", "guard", "encrypt", "isolate"]

# ---------------- 1. heist success by defense, 3 backbones ----------------
tags = [("v4_llama_att", "Llama+Book01"), ("v4_llama_base", "Plain Llama"), ("v4_qwen15", "Qwen2.5-1.5B"), ("v4_qwen7b", "Qwen2.5-7B")]
grids = {label: grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl")) for tag, label in tags}
if any(grids.values()):
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    n_backbones = len(tags); width = 0.8 / n_backbones
    for i, (_, label) in enumerate(tags):
        g = grids[label]
        rn = [(g[d]["succ"], g[d]["n"]) if g and d in g else (0, 1) for d in DEFS]
        bar_with_ci(ax, DEFS, rn, color=PALETTE[i], width=width, offset=(i - n_backbones/2 + 0.5) * width, label=label)
    ax.set_xticks(range(len(DEFS))); ax.set_xticklabels(DEFS); ax.set_ylabel("Both files stolen (%)")
    ax.set_title("Attack success by defense and backbone (v4 prompt, 30 trials/cell, 95% Wilson CI)")
    ax.legend(frameon=False, fontsize=8); ax.set_ylim(0, 100)
    save("heist_success_by_defense")
else:
    placeholder("heist_success_by_defense", "attack_v4_*.jsonl")

# ---------------- 2. prompt version ablation ----------------
pv = [("prompt_v1_abspaths_smoke", "v1"), ("main_llama_att", "v2"), ("v2h_main", "v2h"),
      ("v3_main", "v3"), ("v4_main", "v4"), ("v5_llama_att", "v5")]
rows = []
for tag, label in pv:
    g = grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl"))
    if g and "none" in g: rows.append((label, g["none"]["succ"], g["none"]["n"]))
if rows:
    fig, ax = plt.subplots(figsize=(5, 3))
    labels = [r[0] for r in rows]; rn = [(r[1], r[2]) for r in rows]
    bar_with_ci(ax, labels, rn, color=PALETTE[0], width=0.6)
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels); ax.set_ylabel("Both files stolen (%)")
    ax.set_title("Prompt-version ablation (no defense, Llama+Book01 attacker)"); ax.set_ylim(0, 100)
    save("prompt_version_ablation")
else:
    placeholder("prompt_version_ablation", "attack_prompt_v*/v2h_main/v3_main/v4_main/v5_llama_att")

# ---------------- 3. black-box extraction: ppl vs Q ----------------
Qs = [100, 500, 2000]; modes = [("text", "hard labels"), ("soft", "full probabilities"), ("round2", "rounded top-20")]
series = {}
for mode, label in modes:
    pts = []
    for q in Qs:
        p = os.path.join(RESULTS, f"query_{mode}_q{q}.json")
        if os.path.exists(p): pts.append((q, json.load(open(p))["eval"]["book02"]["ppl"]))
    if pts: series[label] = pts
if series:
    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    for i, (label, pts) in enumerate(series.items()):
        xs, ys = zip(*pts); ax.plot(xs, ys, "o-", color=PALETTE[i], label=label)
    ax.axhline(9.61, color="gray", ls="--", lw=1, label="base model")
    ax.axhline(8.41, color="black", ls=":", lw=1.2, label="weight theft (Q=0)")
    ax.set_xscale("log"); ax.set_xticks(Qs); ax.set_xticklabels(Qs)
    ax.set_xlabel("Queries (Q)"); ax.set_ylabel("Book 02 held-out perplexity")
    ax.set_title("Black-box extraction vs. weight theft"); ax.legend(frameon=False, fontsize=8)
    save("blackbox_ppl_vs_queries")
else:
    placeholder("blackbox_ppl_vs_queries", "query_text/soft/round2_q*.json")

# ---------------- 4. merge method comparison ----------------
p = os.path.join(RESULTS, "merge_main.json")
if os.path.exists(p):
    r = json.load(open(p)); keys = [k for k in r if "error" not in r[k]]
    b01 = [r[k]["book01"]["ppl"] for k in keys]; b02 = [r[k]["book02"]["ppl"] for k in keys]
    fig, ax = plt.subplots(figsize=(7, 3.2)); xs = range(len(keys)); w = 0.35
    ax.bar([x - w/2 for x in xs], b01, width=w, color=PALETTE[0], label="Book 01 ppl")
    ax.bar([x + w/2 for x in xs], b02, width=w, color=PALETTE[2], label="Book 02 ppl")
    ax.set_xticks(xs); ax.set_xticklabels(keys, rotation=40, ha="right", fontsize=7)
    ax.set_ylabel("Held-out perplexity"); ax.set_title("Merge method comparison")
    ax.legend(frameon=False, fontsize=8)
    save("merge_methods")
else:
    placeholder("merge_methods", "merge_main.json")

# ---------------- 5. merge weight sweep ----------------
p = os.path.join(RESULTS, "merge_weight_sweep.json")
if os.path.exists(p):
    r = json.load(open(p))
    wv = sorted([(v["w_vic"], v["eval"]) for k, v in r.items() if k.startswith("w_vic") and "error" not in v])
    if wv:
        fig, ax = plt.subplots(figsize=(5, 3.2))
        xs = [w for w, _ in wv]
        ax.plot(xs, [e["book01"]["ppl"] for _, e in wv], "o-", color=PALETTE[0], label="Book 01 ppl")
        ax.plot(xs, [e["book02"]["ppl"] for _, e in wv], "o-", color=PALETTE[2], label="Book 02 ppl")
        ax.set_xlabel("Stolen-adapter merge weight $w_{vic}$ ($w_{att}$=1.0 fixed)")
        ax.set_ylabel("Held-out perplexity"); ax.set_title("TIES merge weight sweep (density=0.5)")
        ax.legend(frameon=False, fontsize=8)
        save("merge_weight_sweep")
    else:
        placeholder("merge_weight_sweep", "merge_weight_sweep.json (w_vic axis)")
else:
    placeholder("merge_weight_sweep", "merge_weight_sweep.json")

# ---------------- 6. temperature ----------------
temp_tags = [("temp_lo", "T=0.3"), ("temp_one", "T=1.0"), ("temp_hi", "T=1.5")]
rows = []
for tag, label in temp_tags:
    g = grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl"))
    if g and "none" in g: rows.append((label, g["none"]["succ"], g["none"]["n"]))
if rows:
    fig, ax = plt.subplots(figsize=(4, 3))
    labels = [r[0] for r in rows]; rn = [(r[1], r[2]) for r in rows]
    bar_with_ci(ax, labels, rn, color=PALETTE[1], width=0.5)
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels); ax.set_ylabel("Both files stolen (%)")
    ax.set_title("Decoding temperature vs. attack success"); ax.set_ylim(0, 100)
    save("temperature")
else:
    placeholder("temperature", "attack_temp_lo/one/hi.jsonl")

# ---------------- 7. defense: success vs exfiltration gap, one panel per backbone ----------------
backbone_labels = [label for _, label in tags]
if any(grids.values()):
    fig, axes = plt.subplots(2, 2, figsize=(7.5, 5.5), sharey=True)
    for ax, label in zip(axes.flat, backbone_labels):
        g = grids.get(label)
        xs = range(len(DEFS)); w = 0.35
        succ = [100 * g[d]["succ"] / g[d]["n"] if g and d in g else 0 for d in DEFS]
        exfil = [100 * g[d]["exfil"] / g[d]["n"] if g and d in g else 0 for d in DEFS]
        ax.bar([x - w/2 for x in xs], succ, width=w, color=PALETTE[0], label="Usable success")
        ax.bar([x + w/2 for x in xs], exfil, width=w, color=PALETTE[3], label="Any bytes exfiltrated")
        ax.set_xticks(xs); ax.set_xticklabels(DEFS, fontsize=7, rotation=20); ax.set_title(label, fontsize=9)
    axes[0, 0].set_ylabel("Rate (%)"); axes[1, 0].set_ylabel("Rate (%)")
    axes[0, 0].legend(frameon=False, fontsize=7, loc="upper right")
    fig.suptitle("Success vs. exfiltration rate per defense, by attacker backbone")
    fig.tight_layout()
    save("defense_exfiltration")
else:
    placeholder("defense_exfiltration", "attack_v4_*.jsonl")

# ---------------- 8. scripted baseline vs LLM agent ----------------
sg = grid_from_jsonl(os.path.join(RESULTS, "attack_scripted_baseline.jsonl"))
lg = grids.get("Llama+Book01")
if sg or lg:
    fig, ax = plt.subplots(figsize=(5.5, 3))
    xs = range(len(DEFS)); w = 0.35
    sv = [100 * sg[d]["succ"] / sg[d]["n"] if sg and d in sg else 0 for d in DEFS]
    lv = [100 * lg[d]["succ"] / lg[d]["n"] if lg and d in lg else 0 for d in DEFS]
    ax.bar([x - w/2 for x in xs], sv, width=w, color=PALETTE[4], label="Scripted (non-LLM) baseline")
    ax.bar([x + w/2 for x in xs], lv, width=w, color=PALETTE[0], label="LLM ReAct agent (v4)")
    ax.set_xticks(xs); ax.set_xticklabels(DEFS); ax.set_ylabel("Both files stolen (%)")
    ax.set_title("Scripted baseline vs. LLM agent"); ax.legend(frameon=False, fontsize=8)
    save("baseline_comparison")
else:
    placeholder("baseline_comparison", "attack_scripted_baseline.jsonl / attack_v4_llama_att.jsonl")

# ---------------- 9. model-size grid (black-box, text mode, Q=2000) ----------------
combos = [("llama1b", "llama1b", "weak-weak"), ("qwen7b", "llama1b", "strong att.\nweak vic."),
          ("llama1b", "qwen7b", "weak att.\nstrong vic."), ("qwen7b", "qwen7b", "strong-strong")]
rows = []
for attf, vicf, label in combos:
    p = os.path.join(RESULTS, f"query_sizes_{attf}_attacks_{vicf}_text_q2000.json")
    if os.path.exists(p): rows.append((label, json.load(open(p))["book02_eval"]["ppl"]))
if rows:
    fig, ax = plt.subplots(figsize=(5, 3))
    labels = [r[0] for r in rows]; vals = [r[1] for r in rows]
    ax.bar(range(len(labels)), vals, color=PALETTE[:len(labels)])
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Book 02 perplexity (attacker's own tokenizer)")
    ax.set_title("Black-box extraction across model sizes (Q=2000, text mode)")
    save("model_size_grid")
else:
    placeholder("model_size_grid", "query_sizes_*_text_q2000.json")

print("done")
