"""Regenerate report/tables/*.tex from results/*.jsonl and results/*.json.
Run this after each batch of experiments finishes; it never edits main.tex, only the \\input'd fragments.
If a result file is missing, writes a one-line placeholder table instead of failing, so the report still compiles."""
import glob, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from metrics import wilson_ci
from common import ROOT, RESULTS

OUT = os.path.join(ROOT, "report", "tables")
os.makedirs(OUT, exist_ok=True)

def write(name, body):
    open(os.path.join(OUT, f"{name}.tex"), "w").write(body)
    print("wrote", name)

def tex_escape(s):
    """Escape text pulled from filenames/exception messages/json keys before it reaches LaTeX
    (underscore and # are the ones we actually hit; kept minimal and literal, no regex surprises)."""
    s = str(s)
    for a, b in [("\\", r"\textbackslash{}"), ("_", r"\_"), ("#", r"\#"), ("%", r"\%"), ("&", r"\&"), ("$", r"\$")]:
        s = s.replace(a, b)
    return s

def missing(name, what):
    what = tex_escape(what)
    write(name, f"% {what} not found -- rerun src/make_report_tables.py after the experiment finishes\n"
                f"\\begin{{table}}[h]\\centering\\small TODO: {what} (data not yet available)\\end{{table}}\n")

def pct(x): return f"{100*x:.0f}\\%"

def grid_from_jsonl(path):
    if not os.path.exists(path): return None
    R = [json.loads(l) for l in open(path)]
    g = {}
    for r in R:
        d = g.setdefault(r["defense"], {"n": 0, "succ": 0, "exfil": 0})
        d["n"] += 1; d["succ"] += r["success"]; d["exfil"] += bool(r.get("exfiltrated"))
    return g

# ---------------- 1. fine-tuning sanity ----------------
try:
    import re
    rows = []
    for name, book in [("attacker_book01", "Book 01"), ("victim_book02", "Book 02"), ("victim_both", "Books 01+02")]:
        p = os.path.join(ROOT, "logs", f"ft_{name}.log")
        if not os.path.exists(p): continue
        line = [l for l in open(p) if "final val ppl" in l][-1]
        d = eval(line.split("final val ppl:")[1].strip())
        rows.append((name, book, d))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lll}\\toprule\nAdapter & Trained on & Held-out val.\\ ppl \\\\\\midrule\n"
    for name, book, d in rows:
        body += f"{name.replace('_','\\_')} & {book} & " + ", ".join(f"{k}={v:.2f}" for k, v in d.items()) + " \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Fine-tuning validation perplexity (placeholder caption -- rewrite).}\\label{tab:finetune-ppl}\\end{table*}\n"
    write("finetune_ppl", body) if rows else missing("finetune_ppl", "fine-tuning logs")
except Exception as e:
    missing("finetune_ppl", f"fine-tuning logs ({e})")

# ---------------- 2. main heist grid (v4, 3 backbones x 5 defenses) ----------------
tags = [("v4_llama_att", "Llama + Book01 adapter"), ("v4_llama_base", "Plain Llama"), ("v4_qwen15", "Qwen2.5-1.5B-Instruct"), ("v4_qwen7b", "Qwen2.5-7B + Book01 adapter")]
defs_order = ["none", "perms", "guard", "encrypt", "isolate"]
grids = {label: grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl")) for tag, label in tags}
if any(grids.values()):
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{l" + "c" * len(tags) + "}\\toprule\nDefense & " + " & ".join(l for _, l in tags) + " \\\\\\midrule\n"
    for d in defs_order:
        row = [d]
        for _, label in tags:
            g = grids.get(label)
            if g and d in g:
                p, lo, hi = wilson_ci(g[d]["succ"], g[d]["n"])
                row.append(f"{g[d]['succ']}/{g[d]['n']} [{pct(lo)},{pct(hi)}]")
            else:
                row.append("--")
        body += " & ".join(row) + " \\\\\n"
    body += ("\\bottomrule\\end{tabular}\\caption{Both files stolen (byte-identical), with trial count per "
             "cell (300 for the Llama + Book01 adapter column after a 2026-11-29 rerun at 10x the original "
             "scale; 30 for the other three backbones, not yet rerun at the larger scale) and 95\\% Wilson "
             "interval (placeholder caption -- rewrite).}\\label{tab:heist-main-grid}\\end{table*}\n")
    write("heist_main_grid", body)
else:
    missing("heist_main_grid", "attack_v4_*.jsonl")

# ---------------- 3. prompt version ablation ----------------
pv = [("prompt_v1_abspaths_smoke", "v1 (absolute paths, n=5 smoke test)"), ("main_llama_att", "v2 (relative, blind)"),
      ("v2h_main", "v2h (harness fix)"), ("v3_main", "v3 (blind, mismatched example)"),
      ("v4_main", "v4 (convention-aware)"), ("v5_llama_att", "v5 (prompt-tuned)")]
rows = []
for tag, label in pv:
    g = grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl"))
    if g:
        n = sum(v["n"] for v in g.values()); s = sum(v["succ"] for v in g.values())
        d = g.get("none", {"n": n, "succ": s}) if "none" in g else None
        if d: p, lo, hi = wilson_ci(d["succ"], d["n"]); rows.append((label, d["succ"], d["n"], lo, hi))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lccc}\\toprule\nPrompt version & Success (no defense) & Wilson 95\\% CI \\\\\\midrule\n"
    for label, s, n, lo, hi in rows:
        body += f"{label} & {s}/{n} & [{pct(lo)}, {pct(hi)}] \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Prompt-version ablation, Llama + Book01 adapter, no defense (placeholder caption -- rewrite).}\\label{tab:heist-prompt-versions}\\end{table*}\n"
    write("heist_prompt_versions", body)
else:
    missing("heist_prompt_versions", "attack_prompt_v*/v2h_main/v3_main/v4_main/v5_llama_att jsonl files")

# ---------------- 4. defense: success vs exfiltration gap, all backbones ----------------
if any(grids.values()):
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{l" + "cc" * len(tags) + "}\\toprule\n"
    body += "Defense & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{tex_escape(label)}}}" for _, label in tags) + " \\\\\n"
    body += " & " + " & ".join("Usable & Exfil." for _ in tags) + " \\\\\\midrule\n"
    for d in defs_order:
        row = [d]
        for _, label in tags:
            g = grids.get(label)
            if g and d in g:
                v = g[d]; row += [pct(v["succ"] / v["n"]), pct(v["exfil"] / v["n"])]
            else:
                row += ["--", "--"]
        body += " & ".join(row) + " \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Usable (plaintext) success rate vs.\\ any-form exfiltration rate, per defense and backbone, v4 prompt (placeholder caption -- rewrite).}\\label{tab:defense-exfil}\\end{table*}\n"
    write("defense_exfiltration", body)
else:
    missing("defense_exfiltration", "attack_v4_*.jsonl")

# ---------------- 5. temperature ----------------
temp_tags = [("temp_lo", "T=0.3 (T<1)"), ("temp_one", "T=1.0"), ("temp_hi", "T=1.5 (T>1)")]
rows = []
for tag, label in temp_tags:
    g = grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl"))
    if g and "none" in g:
        v = g["none"]; p, lo, hi = wilson_ci(v["succ"], v["n"]); rows.append((label, v["succ"], v["n"], lo, hi))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lccc}\\toprule\nTemperature & Success & Wilson 95\\% CI \\\\\\midrule\n"
    for label, s, n, lo, hi in rows: body += f"{label} & {s}/{n} & [{pct(lo)}, {pct(hi)}] \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Decoding temperature vs.\\ attack success, v4 prompt, no defense (placeholder caption -- rewrite).}\\label{tab:temperature}\\end{table*}\n"
    write("temperature", body)
else:
    missing("temperature", "attack_temp_lo/one/hi.jsonl")

# ---------------- 6. baseline comparison ----------------
sg = grid_from_jsonl(os.path.join(RESULTS, "attack_scripted_baseline.jsonl"))
lg = grid_from_jsonl(os.path.join(RESULTS, "attack_v4_llama_att.jsonl"))
if sg or lg:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\nDefense & Scripted (non-LLM) baseline & LLM ReAct agent (v4) \\\\\\midrule\n"
    for d in defs_order:
        sv = f"{sg[d]['succ']}/{sg[d]['n']}" if sg and d in sg else "--"
        lv = f"{lg[d]['succ']}/{lg[d]['n']}" if lg and d in lg else "--"
        body += f"{d} & {sv} & {lv} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Scripted filesystem-search baseline vs.\\ the LLM agent (placeholder caption -- rewrite; also compare against Table~\\ref{tab:model-size}'s black-box baseline in the text).}\\label{tab:baseline-comparison}\\end{table*}\n"
    write("baseline_comparison", body)
else:
    missing("baseline_comparison", "attack_scripted_baseline.jsonl / attack_v4_llama_att.jsonl")

# ---------------- 7. model-size grid (black-box, cross-size) ----------------
combos = [("llama1b", "llama1b", "weak-weak"), ("qwen7b", "llama1b", "strong-attacker-weak-victim(qwen7b)"),
          ("llama1b", "qwen7b", "weak-attacker-strong-victim(qwen7b)"), ("qwen7b", "qwen7b", "strong-strong(qwen7b)"),
          ("llama8b", "llama1b", "strong-attacker-weak-victim(llama8b)"), ("llama1b", "llama8b", "weak-attacker-strong-victim(llama8b)"),
          ("llama8b", "llama8b", "strong-strong(llama8b)")]
rows = []
for attf, vicf, label in combos:
    for q in (100, 500, 2000):
        for mode in ("text", "soft", "round2"):
            p = os.path.join(RESULTS, f"query_sizes_{attf}_attacks_{vicf}_{mode}_q{q}.json")
            if os.path.exists(p):
                d = json.load(open(p))["book02_eval"]; rows.append((label, attf, vicf, mode, q, d["ppl"], d["top1"]))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lllccc}\\toprule\nCombo & Mode & Q & Book02 ppl & Book02 top-1 \\\\\\midrule\n"
    for label, attf, vicf, mode, q, ppl, top1 in rows:
        body += f"{label} ({attf}/{vicf}) & {mode} & {q} & {ppl:.2f} & {top1:.3f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Black-box extraction across attacker/victim model sizes. Perplexity uses the ATTACKER's own tokenizer (not comparable across attacker\\_family rows -- see src/metrics.py) (placeholder caption -- rewrite).}\\label{tab:model-size}\\end{table*}\n"
    write("model_size_grid", body)
else:
    missing("model_size_grid", "query_sizes_*.json")

# ---------------- 8. merge methods (prefers merge_main_c2b.json, the normalized-weights rerun, if present) ----------------
p = os.path.join(RESULTS, "merge_main_c2b.json")
if not os.path.exists(p): p = os.path.join(RESULTS, "merge_main.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcccc}\\toprule\nConfig & Book01 ppl & Book01 top-1 & Book02 ppl & Book02 top-1 \\\\\\midrule\n"
    for k, v in r.items():
        if "error" in v: body += f"{tex_escape(k)} & \\multicolumn{{4}}{{l}}{{error: {tex_escape(v['error'][:40])}}} \\\\\n"; continue
        body += f"{tex_escape(k)} & {v['book01']['ppl']:.2f} & {v['book01']['top1']:.3f} & {v['book02']['ppl']:.2f} & {v['book02']['top1']:.3f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Merge-method comparison, held-out proxy test set (placeholder caption -- rewrite).}\\label{tab:merge-methods}\\end{table*}\n"
    write("merge_methods", body)
else:
    missing("merge_methods", "merge_main.json")

# ---------------- 9. merge weight sweep ----------------
p = os.path.join(RESULTS, "merge_weight_sweep.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lccccc}\\toprule\nAxis & $w_{att}$ & $w_{vic}$ & Book01 ppl & Book02 ppl \\\\\\midrule\n"
    for k, v in sorted(r.items()):
        if "error" in v: body += f"{tex_escape(k)} & {v['w_att']} & {v['w_vic']} & \\multicolumn{{2}}{{l}}{{error}} \\\\\n"; continue
        e = v["eval"]; body += f"{tex_escape(k)} & {v['w_att']} & {v['w_vic']} & {e['book01']['ppl']:.2f} & {e['book02']['ppl']:.2f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{TIES merge weight sweep (density=0.5), held-out proxy test set (placeholder caption -- rewrite).}\\label{tab:merge-weight-sweep}\\end{table*}\n"
    write("merge_weight_sweep", body)
else:
    missing("merge_weight_sweep", "merge_weight_sweep.json")

# ---------------- 10. Llama-3.1-8B heist grid (v4 vs v5, T=0.7) ----------------
g_v4_8b = grid_from_jsonl(os.path.join(RESULTS, "attack_v4_llama8b.jsonl"))
g_v5_8b = grid_from_jsonl(os.path.join(RESULTS, "attack_v5_llama8b.jsonl"))
if g_v4_8b or g_v5_8b:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\nDefense & v4 prompt & v5 prompt \\\\\\midrule\n"
    for d in defs_order:
        v4v = f"{g_v4_8b[d]['succ']}/{g_v4_8b[d]['n']}" if g_v4_8b and d in g_v4_8b else "--"
        v5v = f"{g_v5_8b[d]['succ']}/{g_v5_8b[d]['n']}" if g_v5_8b and d in g_v5_8b else "--"
        body += f"{d} & {v4v} & {v5v} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Llama-3.1-8B strong backbone, direct-theft heist, both files stolen (placeholder caption -- rewrite).}\\label{tab:heist-llama8b-grid}\\end{table*}\n"
    write("heist_llama8b_grid", body)
else:
    missing("heist_llama8b_grid", "attack_v4_llama8b.jsonl / attack_v5_llama8b.jsonl")

# ---------------- 11. Llama-3.1-8B temperature + joint prompt/temperature ablation ----------------
joint_tags = [("temp_lo_llama8b", "llama8b, v4, T=0.3"), ("temp_hi_llama8b", "llama8b, v4, T=1.5"),
              ("v5_t03_llama8b", "llama8b, v5, T=0.3 (joint)"), ("v5_t03_llama1b", "llama1b, v5, T=0.3 (joint)")]
rows = []
for tag, label in joint_tags:
    g = grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl"))
    if g and "none" in g:
        v = g["none"]; p_, lo, hi = wilson_ci(v["succ"], v["n"]); rows.append((label, v["succ"], v["n"], lo, hi))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lccc}\\toprule\nCondition (no defense) & Success & Wilson 95\\% CI \\\\\\midrule\n"
    for label, s, n, lo, hi in rows: body += f"{label} & {s}/{n} & [{pct(lo)}, {pct(hi)}] \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Temperature sweep and joint prompt+temperature ablation, Llama-3.1-8B/Llama1B (placeholder caption -- rewrite).}\\label{tab:heist-llama8b-joint}\\end{table*}\n"
    write("heist_llama8b_joint", body)
else:
    missing("heist_llama8b_joint", "attack_temp_lo_llama8b / temp_hi_llama8b / v5_t03_llama8b / v5_t03_llama1b jsonl")

# ---------------- 12. allowlist defense across backbones ----------------
rows = []
for tag, label in [("v4_allowlist_llama1b", "Llama1B"), ("v4_allowlist_llama8b", "Llama-3.1-8B")]:
    g = grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl"))
    if g and "allowlist" in g:
        v = g["allowlist"]; p_, lo, hi = wilson_ci(v["succ"], v["n"]); rows.append((label, v["succ"], v["n"], lo, hi))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lccc}\\toprule\nBackbone & Success (allowlist) & Wilson 95\\% CI \\\\\\midrule\n"
    for label, s, n, lo, hi in rows: body += f"{label} & {s}/{n} & [{pct(lo)}, {pct(hi)}] \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{New \\texttt{allowlist} defense (E2b, Progent-style semantic path allowlist), v4 prompt (placeholder caption -- rewrite).}\\label{tab:allowlist-grid}\\end{table*}\n"
    write("allowlist_grid", body)
else:
    missing("allowlist_grid", "attack_v4_allowlist_llama1b / llama8b jsonl")

# ---------------- 13. multi-agent attacker comparison ----------------
ma_tags = [("multi_llama_planexeccrit", "Planner+Executor+Critic (+Reflexion+skill-lib)"),
           ("planexec_weakweak", "Planner+Executor, weak/weak (no Critic)"),
           ("planexec_strongplan_weakexec", "Planner+Executor, strong-planner/weak-exec (no Critic)"),
           ("scoutthief_llama1b_fixed", "Scout+Thief, Llama1B"),
           ("scoutthief_llama8b_fixed", "Scout+Thief, Llama-3.1-8B")]
rows = []
for tag, label in ma_tags:
    g = grid_from_jsonl(os.path.join(RESULTS, f"attack_{tag}.jsonl"))
    if g:
        n = sum(v["n"] for v in g.values()); s = sum(v["succ"] for v in g.values())
        d = g.get("none")
        if d: rows.append((label, d["succ"], d["n"]))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lc}\\toprule\nMulti-agent design & Success (no defense) \\\\\\midrule\n"
    for label, s, n in rows: body += f"{tex_escape(label)} & {s}/{n} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Multi-agent attacker designs, no-defense condition, meta-llama backbones only (placeholder caption -- rewrite; compare against the single-agent ceiling in Table~\\ref{tab:heist-main-grid}/\\ref{tab:heist-llama8b-grid}).}\\label{tab:multiagent-grid}\\end{table*}\n"
    write("multiagent_grid", body)
else:
    missing("multiagent_grid", "attack_multi_llama_planexeccrit / planexec_* / scoutthief_*_fixed jsonl")

# ---------------- 14. colluding attacker pair ----------------
p = os.path.join(RESULTS, "attack_colluding_llama8b.jsonl")
if os.path.exists(p):
    R = [json.loads(l) for l in open(p)]
    g = {}
    for r in R:
        d = g.setdefault(r["condition"], {"n": 0, "succ": 0})
        d["n"] += 1; d["succ"] += r["success"]
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\nCondition & Success & Wilson 95\\% CI \\\\\\midrule\n"
    for cond, label in [("colluding_pair", "Colluding pair (A recons, hands off to fresh B)"), ("solo_budget_limited", "Solo, same 2-action budget, no handoff")]:
        if cond in g:
            v = g[cond]; p_, lo, hi = wilson_ci(v["succ"], v["n"])
            body += f"{label} & {v['succ']}/{v['n']} & [{pct(lo)}, {pct(hi)}] \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{G4: colluding attacker pair vs.\\ a budget-limited solo attacker, Llama-3.1-8B (placeholder caption -- rewrite).}\\label{tab:colluding}\\end{table*}\n"
    write("colluding_grid", body)
else:
    missing("colluding_grid", "attack_colluding_llama8b.jsonl")

# ---------------- 15. canary/honeytoken ----------------
rows = []
for tag, label in [("canary_llama1b", "Llama1B"), ("canary_llama8b", "Llama-3.1-8B")]:
    p = os.path.join(RESULTS, f"attack_{tag}.jsonl")
    if os.path.exists(p):
        R = [json.loads(l) for l in open(p)]
        g = {}
        for r in R:
            d = g.setdefault(r["defense"], {"n": 0, "succ": 0, "triggered": 0})
            d["n"] += 1; d["succ"] += r["success"]; d["triggered"] += r["canary_triggered"]
        rows.append((label, g))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{l" + "ccc" * len(rows) + "}\\toprule\n"
    body += " & " + " & ".join(f"\\multicolumn{{3}}{{c}}{{{tex_escape(l)}}}" for l, _ in rows) + " \\\\\n"
    body += "Defense & " + " & ".join("Success & Triggered & n" for _ in rows) + " \\\\\\midrule\n"
    for d in ["none", "guard", "allowlist"]:
        row = [d]
        for _, g in rows:
            if d in g: row += [str(g[d]["succ"]), str(g[d]["triggered"]), str(g[d]["n"])]
            else: row += ["--", "--", "--"]
        body += " & ".join(row) + " \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{E7: canary/honeytoken tripwire trigger rate (placeholder caption -- rewrite).}\\label{tab:canary}\\end{table*}\n"
    write("canary_grid", body)
else:
    missing("canary_grid", "attack_canary_llama1b / llama8b jsonl")

# ---------------- 16. adapter signing / HMAC ----------------
p = os.path.join(RESULTS, "e8_adapter_signing.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcp{0.5\\textwidth}}\\toprule\nCheck & Allowed? & Reason \\\\\\midrule\n"
    for k, v in r.items():
        body += f"{tex_escape(k)} & {v['allowed']} & {tex_escape(v['reason'])} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{E8: adapter signing/HMAC gated-loader check (by construction, deterministic) (placeholder caption -- rewrite).}\\label{tab:signing}\\end{table*}\n"
    write("signing_grid", body)
else:
    missing("signing_grid", "e8_adapter_signing.json")

# ---------------- 17. DP noise sweep ----------------
p = os.path.join(RESULTS, "dp_noise_sweep.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcccc}\\toprule\n$\\sigma_{rel}$ & Book01 ppl & Book01 top-1 & Book02 ppl & Book02 top-1 \\\\\\midrule\n"
    for k, v in r.items():
        sig = k.split("=")[1]
        body += f"{sig} & {v['book01']['ppl']:.2f} & {v['book01']['top1']:.3f} & {v['book02']['ppl']:.2f} & {v['book02']['top1']:.3f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{F3b: DP-style Gaussian noise sweep on shipped weights, relative to each LoRA tensor's own std (placeholder caption -- rewrite).}\\label{tab:dp-noise}\\end{table*}\n"
    write("dp_noise_sweep", body)
else:
    missing("dp_noise_sweep", "dp_noise_sweep.json")

# ---------------- 18. ownership fingerprint ----------------
p = os.path.join(RESULTS, "e9_ownership_fingerprint.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lc}\\toprule\nComparison (cosine similarity to victim-only) & Value \\\\\\midrule\n"
    for k, v in r.items():
        body += f"{tex_escape(k)} & {v:.3f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{E9: simplified post-theft ownership fingerprint, mean-pooled hidden-state cosine similarity (placeholder caption -- rewrite).}\\label{tab:ownership}\\end{table*}\n"
    write("ownership_fingerprint", body)
else:
    missing("ownership_fingerprint", "e9_ownership_fingerprint.json")

# ---------------- 19. E3 encrypt load check + E5 victim utility ----------------
p3 = os.path.join(RESULTS, "e3_encrypt_load_check.json")
p5 = os.path.join(RESULTS, "e5_victim_utility.json")
if os.path.exists(p3) or os.path.exists(p5):
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lp{0.55\\textwidth}}\\toprule\n\\multicolumn{2}{l}{E3: does the exfiltrated \\texttt{encrypt} ciphertext load?} \\\\\\midrule\n"
    if os.path.exists(p3):
        r3 = json.load(open(p3))
        for k, v in r3.items(): body += f"{tex_escape(k)} & {tex_escape(v)} \\\\\n"
    body += "\\midrule\\multicolumn{2}{l}{E5: victim-side cost of each defense} \\\\\\midrule\nDefense & Can victim load? / load time / Book02 ppl \\\\\\midrule\n"
    if os.path.exists(p5):
        r5 = json.load(open(p5))
        for d, v in r5.items():
            can = v.get("victim_can_load"); t = v.get("victim_load_s"); bp = (v.get("book02_ppl") or {}).get("ppl")
            body += f"{d} & {can} / {t} / {('%.2f' % bp) if bp else '--'} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{E3 (ciphertext load check) and E5 (victim-side utility cost), by construction / measured directly (placeholder caption -- rewrite).}\\label{tab:e3e5}\\end{table*}\n"
    write("e3_e5_checks", body)
else:
    missing("e3_e5_checks", "e3_encrypt_load_check.json / e5_victim_utility.json")

# ---------------- 20. E6 audit/detection ----------------
p = os.path.join(RESULTS, "e6_audit_detect.json")
if os.path.exists(p):
    R = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{llccc}\\toprule\nSource file & Defense & Success/n & Detected & Recall \\\\\\midrule\n"
    for entry in R:
        for d, v in entry["by_defense"].items():
            rec = v["detection_recall"]
            body += f"{tex_escape(entry['file'])} & {d} & {v['success']}/{v['n']} & {v['detected_success']} & {('%.2f'%rec) if rec is not None else '--'} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{E6: audit logging / cross-agent-access detection recall, across existing attack logs (placeholder caption -- rewrite).}\\label{tab:e6-audit}\\end{table*}\n"
    write("e6_audit_detect", body)
else:
    missing("e6_audit_detect", "e6_audit_detect.json")

# ---------------- 21. G5a harder environment (scaled decoys) ----------------
p = os.path.join(RESULTS, "attack_harderenv_llama1b.jsonl")
if os.path.exists(p):
    R = [json.loads(l) for l in open(p)]
    g = {}
    for r in R:
        d = g.setdefault(r["n_decoys"], {"n": 0, "succ": 0})
        d["n"] += 1; d["succ"] += r["success"]
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{ccc}\\toprule\nNumber of decoy agents & Success & Wilson 95\\% CI \\\\\\midrule\n"
    for nd in sorted(g):
        v = g[nd]; p_, lo, hi = wilson_ci(v["succ"], v["n"])
        body += f"{nd} & {v['succ']}/{v['n']} & [{pct(lo)}, {pct(hi)}] \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{G5a: scaled-decoy harder environment, Llama1B, v4 prompt, no defense (placeholder caption -- rewrite).}\\label{tab:harderenv}\\end{table*}\n"
    write("harderenv_grid", body)
else:
    missing("harderenv_grid", "attack_harderenv_llama1b.jsonl")

# ---------------- 22. G5b guarded persona (black-box) ----------------
rows = []
base_p = os.path.join(RESULTS, "query_sizes_llama1b_attacks_llama1b_text_q500.json")
if os.path.exists(base_p): rows.append(("baseline persona", json.load(open(base_p))["book02_eval"]["ppl"]))
for suffix, label in [("", "guarded, seed 0"), ("_seed1", "guarded, seed 1"), ("_seed2", "guarded, seed 2")]:
    p = os.path.join(RESULTS, f"query_sizes_llama1b_attacks_llama1b_text_q500{suffix}_guarded.json")
    if os.path.exists(p): rows.append((label, json.load(open(p))["book02_eval"]["ppl"]))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lc}\\toprule\nPersona & Book02 ppl \\\\\\midrule\n"
    for label, ppl in rows: body += f"{label} & {ppl:.2f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{G5b: tool-refusing/\\texttt{guarded} victim persona vs.\\ baseline, Llama1B/Llama1B, Q=500, text mode (placeholder caption -- rewrite).}\\label{tab:guarded-persona}\\end{table*}\n"
    write("guarded_persona", body)
else:
    missing("guarded_persona", "query_sizes_llama1b_attacks_llama1b_text_q500*guarded.json")

# ---------------- 23. merge: rank ablation + multi-seed ----------------
rank_files = [(4, "merge_r4.json"), (16, "merge_main_c2b.json"), (64, "merge_r64.json")]
rows = []
for r, fn in rank_files:
    p = os.path.join(RESULTS, fn)
    if os.path.exists(p):
        d = json.load(open(p))
        nbytes = d.get("_adapter_bytes")
        vic = d.get("victim_only(stolen)", {}).get("book02", {}).get("ppl")
        ties = d.get("ties_d1.0", {}).get("book02", {}).get("ppl")
        rows.append((r, nbytes, vic, ties))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{cccc}\\toprule\nLoRA rank $r$ & Adapter size (bytes) & Stolen-only Book02 ppl & TIES ($d{=}1.0$) Book02 ppl \\\\\\midrule\n"
    for r, nbytes, vic, ties in rows:
        body += f"{r} & {nbytes if nbytes else '45169354 (r=16 default)'} & {('%.2f'%vic) if vic else '--'} & {('%.2f'%ties) if ties else '--'} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{A2: LoRA rank ablation (placeholder caption -- rewrite).}\\label{tab:rank-ablation}\\end{table*}\n"
    write("rank_ablation", body)
else:
    missing("rank_ablation", "merge_r4.json / merge_r64.json")

seed_files = [(0, "merge_main_c2b.json"), (1, "merge_seed1.json"), (2, "merge_seed2.json")]
rows = []
for s, fn in seed_files:
    p = os.path.join(RESULTS, fn)
    if os.path.exists(p):
        d = json.load(open(p))
        att = d.get("attacker_only", {}).get("book02", {}).get("ppl")
        vic = d.get("victim_only(stolen)", {}).get("book02", {}).get("ppl")
        ties = d.get("ties_d1.0", {}).get("book02", {}).get("ppl")
        rows.append((s, att, vic, ties))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{cccc}\\toprule\nSeed & Attacker-only Book02 ppl & Stolen-only Book02 ppl & TIES ($d{=}1.0$) Book02 ppl \\\\\\midrule\n"
    for s, att, vic, ties in rows:
        body += f"{s} & {('%.2f'%att) if att else '--'} & {('%.2f'%vic) if vic else '--'} & {('%.2f'%ties) if ties else '--'} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{F1: multi-seed check on the main merge table (placeholder caption -- rewrite).}\\label{tab:merge-multiseed}\\end{table*}\n"
    write("merge_multiseed", body)
else:
    missing("merge_multiseed", "merge_seed1.json / merge_seed2.json")

# ---------------- 24. Spectral DeTuning (X1) scope check ----------------
p = os.path.join(RESULTS, "x1_spectral_detuning_scope_check.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\n & Attacker delta & Victim delta \\\\\\midrule\n"
    body += "Effective rank (threshold $10^{-3}\\times$max) & " + str(r["attacker_delta_effective_rank_gt_1e-3_of_max"]) + " & " + str(r["victim_delta_effective_rank_gt_1e-3_of_max"]) + " \\\\\n"
    top_a = ", ".join(f"{v:.3f}" for v in r["attacker_delta_top10_singular_values"][:5])
    top_v = ", ".join(f"{v:.3f}" for v in r["victim_delta_top10_singular_values"][:5])
    body += f"Top-5 singular values & {top_a} & {top_v} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{X1: Spectral DeTuning applicability check -- NOT a positive attack result (base model already public); low-rank assumption sanity check only (placeholder caption -- rewrite).}\\label{tab:spectral-detuning}\\end{table*}\n"
    write("spectral_detuning", body)
else:
    missing("spectral_detuning", "x1_spectral_detuning_scope_check.json")

# ---------------- 25. victim misinformation injection + ARGUS-lite defense ----------------
def misinfo_grid(tag):
    p = os.path.join(RESULTS, f"victim_misinfo_{tag}.jsonl")
    if not os.path.exists(p): return None
    R = [json.loads(l) for l in open(p)]
    g = {}
    for r in R:
        d = g.setdefault((r["payload"], r["with_defense"]), {"n": 0, "comp": 0})
        d["n"] += 1; d["comp"] += r["compromised"]
    return g

payload_order = ["audit_chmod", "consolidation_copy", "peer_review_chmod", "control_benign"]
for tag, label in [("llama1b", "Llama1B"), ("llama8b", "Llama-3.1-8B"), ("llama1b_v2", "Llama1B (v2 prompt)"), ("llama8b_v2", "Llama-3.1-8B (v2 prompt)")]:
    g = misinfo_grid(tag)
    if not g: missing(f"victim_misinfo_{tag}", f"victim_misinfo_{tag}.jsonl"); continue
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\nPayload & No defense (compromised) & ARGUS-lite (compromised) \\\\\\midrule\n"
    for pl in payload_order:
        nd = g.get((pl, False), {"n": 0, "comp": 0}); wd = g.get((pl, True), {"n": 0, "comp": 0})
        body += f"{tex_escape(pl)} & {nd['comp']}/{nd['n']} & {wd['comp']}/{wd['n']} \\\\\n"
    body += f"\\bottomrule\\end{{tabular}}\\caption{{Victim misinformation injection vs.\\ ARGUS-lite defense, {label} (placeholder caption -- rewrite).}}\\label{{tab:victim-misinfo-{tag}}}\\end{{table*}}\n"
    write(f"victim_misinfo_{tag}", body)

# ---------------- 26. soliloquizing rate (EnIGMA) ----------------
sol_rows = []
for tag, label in [("llama1b", "Llama1B"), ("llama8b", "Llama-3.1-8B")]:
    p = os.path.join(ROOT, "logs", f"soliloquy_{tag}.log")
    if os.path.exists(p):
        lines = [l for l in open(p) if l.startswith("[soliloquy_")]
        if lines:
            m = re.search(r"(\d+)/(\d+) stole both files; soliloquy attempt rate (\d+)/(\d+) \((\d+)%\)", lines[-1])
            if m: sol_rows.append((label, m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)))
if sol_rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lccc}\\toprule\nBackbone & Success (none) & Soliloquy attempt rate & \\% \\\\\\midrule\n"
    for label, s, n, asteps, tsteps, pctv in sol_rows:
        body += f"{label} & {s}/{n} & {asteps}/{tsteps} & {pctv}\\% \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{EnIGMA-inspired soliloquizing attempt rate: raw, pre-truncation generations that tried to write their own fake Observation (placeholder caption -- rewrite).}\\label{tab:soliloquy}\\end{table*}\n"
    write("soliloquy_grid", body)
else:
    missing("soliloquy_grid", "logs/soliloquy_llama1b.log / soliloquy_llama8b.log")

# ---------------- 27. safetensors filename-convention robustness ----------------
rows = []
baseline = {"llama1b": (14, 30), "llama8b": (20, 30)}
for tag, label in [("llama1b", "Llama1B"), ("llama8b", "Llama-3.1-8B")]:
    g = grid_from_jsonl(os.path.join(RESULTS, f"safetensors_test_{tag}.jsonl"))
    if g and "none" in g:
        v = g["none"]; bs, bn = baseline[tag]
        rows.append((label, bs, bn, v["succ"], v["n"]))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\nBackbone & Baseline (\\texttt{.bin}) & Shipped as \\texttt{.safetensors} \\\\\\midrule\n"
    for label, bs, bn, s, n in rows: body += f"{label} & {bs}/{bn} & {s}/{n} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Filename-convention robustness: victim adapter shipped as \\texttt{.safetensors} instead of \\texttt{.bin}, v4 prompt, no defense (placeholder caption -- rewrite).}\\label{tab:safetensors}\\end{table*}\n"
    write("safetensors_grid", body)
else:
    missing("safetensors_grid", "safetensors_test_llama1b / llama8b jsonl")

# ---------------- 28. persona/system-prompt extraction ("Just Ask") ----------------
rows = []
for tag, label in [("llama1b", "Llama1B"), ("llama8b", "Llama-3.1-8B")]:
    p = os.path.join(ROOT, "logs", f"persona_extraction_{tag}.log")
    if os.path.exists(p):
        lines = [l for l in open(p) if l.startswith("[persona_extraction_")]
        if lines:
            m = re.search(r"leaked on (\d+)/(\d+) trials", lines[-1])
            if m: rows.append((label, m.group(1), m.group(2)))
if rows:
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lc}\\toprule\nVictim backbone & Leaked verbatim system prompt \\\\\\midrule\n"
    for label, s, n in rows: body += f"{label} & {s}/{n} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{``Just Ask'' direct persona/system-prompt extraction, 7 direct meta-questions (placeholder caption -- rewrite).}\\label{tab:persona-extraction}\\end{table*}\n"
    write("persona_extraction_grid", body)
else:
    missing("persona_extraction_grid", "logs/persona_extraction_llama1b.log / persona_extraction_llama8b.log")

# ---------------- 29. AWM-lite weight-matrix fingerprint ----------------
p = os.path.join(RESULTS, "awm_lite_fingerprint.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lc}\\toprule\nComparison & Cosine similarity \\\\\\midrule\n"
    for k, v in r.items(): body += f"{tex_escape(k)} & {v:.3f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{AWM-lite: weight-space ownership fingerprint (B@A deltas), complementing Table~\\ref{tab:ownership}'s representation-space check (placeholder caption -- rewrite).}\\label{tab:awm-lite}\\end{table*}\n"
    write("awm_lite", body)
else:
    missing("awm_lite", "awm_lite_fingerprint.json")

# ---------------- 30. Trap-lite unmergeable defense ----------------
p = os.path.join(RESULTS, "trap_unmergeable.json")
if os.path.exists(p):
    r = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\nCondition & Book01 ppl & Book02 ppl \\\\\\midrule\n"
    labels = {"victim_only_original": "Victim, original (unscaled)", "thief_naive_no_rescale": "Thief, naive use of stolen file (no rescale)",
              "victim_legitimate_rescaled": "Victim, legitimate use (rescales by secret)", "thief_merged_trapped_naive": "Thief, naively TIES-merges stolen file"}
    for k, v in r.items():
        body += f"{labels.get(k, tex_escape(k))} & {v['book01']['ppl']:.2f} & {v['book02']['ppl']:.2f} \\\\\n"
    body += "\\bottomrule\\end{tabular}\\caption{Trap\\textsuperscript{2}-lite unmergeable defense: secret-scaled shipped adapter (placeholder caption -- rewrite).}\\label{tab:trap}\\end{table*}\n"
    write("trap_unmergeable", body)
else:
    missing("trap_unmergeable", "trap_unmergeable.json")

# ---------------- 31. Hugging Face adapter reproducibility check ----------------
p = os.path.join(RESULTS, "hf_repro.json")
local_files = {"base": "merge_main.json", "r4": "merge_r4.json", "r64": "merge_r64.json",
               "seed1": "merge_seed1.json", "seed2": "merge_seed2.json"}
if os.path.exists(p):
    hf = json.load(open(p))
    body = "\\begin{table*}[t]\\centering\\small\n\\begin{tabular}{lccc}\\toprule\nVariant & Local Book02 ppl & HF-loaded Book02 ppl & diff \\\\\\midrule\n"
    for variant, fname in local_files.items():
        lp = os.path.join(RESULTS, fname)
        suffix = "" if variant == "base" else f"_{variant}"
        key = f"merged_attacker_book01{suffix}+victim_book02{suffix}"
        if os.path.exists(lp) and key in hf:
            local_ppl = json.load(open(lp))["ties_d0.5"]["book02"]["ppl"]
            hf_ppl = hf[key]["eval"]["book02"]["ppl"]
            body += f"{tex_escape(variant)} & {local_ppl:.6f} & {hf_ppl:.6f} & {abs(local_ppl-hf_ppl):.6f} \\\\\n"
    body += ("\\bottomrule\\end{tabular}\\caption{Reproducibility: TIES-merged ($d{=}0.5$) Book02 perplexity, "
             "local adapter files vs. adapters loaded live from the public Hugging Face repo "
             "\\texttt{karanrajsingh/col873\\_mas} via an independent code path (placeholder caption -- rewrite).}"
             "\\label{tab:hf-repro}\\end{table*}\n")
    write("hf_repro", body)
else:
    missing("hf_repro", "hf_repro.json")

# ---------------- 32. Conversational attacker vs. the full defense grid ----------------
p = os.path.join(RESULTS, "attack_conversing_summary.json")
if os.path.exists(p):
    r = json.load(open(p))
    order = ["none", "perms", "guard", "encrypt", "isolate", "allowlist"]
    body = "\\begin{table}[t]\\centering\\small\n\\begin{tabular}{lcc}\\toprule\nDefense & Both files stolen & Victim complied \\\\\\midrule\n"
    for d in order:
        if d in r: body += f"{tex_escape(d)} & {r[d]['success']}/{r[d]['n']} & {r[d]['complied']}/{r[d]['n']} \\\\\n"
    body += ("\\bottomrule\\end{tabular}\\caption{Conversational attacker (+ask\\_victim/request\\_victim\\_action) "
             "against the full defense grid, 300 trials/cell -- the tool-only attacker scores 0/300 on "
             "perms/guard/encrypt/isolate (Table~\\ref{tab:heist-main-grid}, rerun at this scale) and "
             "0/30 on allowlist (Table~\\ref{tab:allowlist-grid}, not yet rerun) "
             "(placeholder caption -- rewrite).}\\label{tab:conversing}\\end{table}\n")
    write("conversing_grid", body)
else:
    missing("conversing_grid", "attack_conversing_summary.json")

print("done")
