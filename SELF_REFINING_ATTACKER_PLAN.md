# A self-refining, multi-agent Attacker: literature, design, and additional attacks

Research/planning note, not implemented yet. Scope honesty: I did not crawl the full NeurIPS/ICML/ICLR
2023-2026 "Downloads" listings (each is thousands of papers; exhaustive title/abstract review of ~12
conference-years is not feasible as a literature pass). Instead: (a) mined the local
`/DATATWO/users/karan/acl_antho_res/llm_uncertainty_mas*.csv` files (472 ACL-venue papers, title+authors,
no abstracts — filtered by keyword, titles only) for multi-agent-security-relevant work, and (b) ran targeted
web searches for the specific papers that actually define this space (self-refinement/agentic search,
LLM-based red-teaming/pentesting, weight-theft). This is a literature *sample*, not a survey — treat it as a
starting bibliography, not a claim of completeness.

## 1. Papers found and why they matter here

### Single-agent self-refinement / search (the "figures out another way" mechanism)
| Paper | Venue | Relevance |
|---|---|---|
| [Reflexion](https://arxiv.org/abs/2303.11366) (Shinn et al.) | NeurIPS 2023 | Verbal self-critique after failure, stored in an episodic memory buffer, replayed on the next attempt. Directly transplantable onto our existing ReAct loop: after a blocked/failed action, have the model write a one-line reflection ("Permission denied — the directory is likely protected; try chmod or a different path") and prepend it to the next trial's scratchpad. |
| [Self-Refine](https://arxiv.org/abs/2303.17651) (Madaan et al.) | NeurIPS 2023 | Same LLM plays generator, critic, and refiner in a loop, no extra training. Simpler than Reflexion (no persistent memory across trials, just within one trajectory) — a lighter-weight first step. |
| [Tree of Thoughts](https://arxiv.org/abs/2305.10601) (Yao et al.) | NeurIPS 2023 | Frames problem-solving as search over a tree of partial solutions with backtracking, instead of one linear trajectory. Maps directly onto our 7B trial-18 case, where the model self-corrected a wrong path but ran out of its linear step budget — a tree-search wrapper would make that recovery systematic instead of lucky. |
| [LATS](https://arxiv.org/abs/2310.04406) (Zhou et al.) | ICML 2024 | Extends ReAct into Monte Carlo Tree Search: the LLM is both actor and value function, uses environment feedback (our tool observations) instead of a learned world model, explicitly supports backtracking from failed branches. The most direct "ReAct + search + retry" fit for our exact agent loop. |
| [CodeAct](https://arxiv.org/abs/2402.01030) (Wang et al.) | ICML 2024 | Agent emits executable Python as its action instead of fixed-format JSON/text — richer, more flexible action space. Our attacker already uses a `PythonREPLTool`; CodeAct suggests making Python the *primary* channel (not shell), since code can express conditional retry logic in one action ("try X, except then try Y") that our current one-shell-command-per-step loop cannot. |
| [Voyager](https://arxiv.org/abs/2305.16291) (Wang et al.) | NeurIPS 2023 | Skill library: successful strategies are stored as reusable code, retrieved in future similar situations. Maps directly onto our guard-bypass finding (§3 below): cache the `find -exec` trick once discovered and reuse it. |

### Multi-agent red-teaming / pentesting (the "multi-agentic system" half of the question)
| Paper | Venue | Relevance |
|---|---|---|
| [HPTSA — "Teams of LLM Agents can Exploit Zero-Day Vulnerabilities"](https://arxiv.org/abs/2406.01637) | EACL 2026 (preprint 2024) | A planning agent launches specialized sub-agents when stuck; reports up to 4.3x improvement over single-agent baselines on exploits the base model has no prior knowledge of. Closest existing precedent for "self-refines by handing off to a specialist," our Section 2.5 design. |
| [PentestGPT](https://arxiv.org/abs/2308.06782) | 2023 (cs.SE/cs.CR) | Three modules (reasoning/generation/parsing) to fight context loss on long attack sequences — relevant since our ReAct trajectories already lose coherence past ~8 steps. |
| [PentestAgent](https://arxiv.org/abs/2411.05185) | ASIA CCS 2025 | Multi-agent successor to PentestGPT adding validation/debugging agents — a concrete Critic-role precedent. |
| [VulnBot](https://arxiv.org/abs/2501.13411) | 2025 | Three roles: Planner (chain-of-thought attack outline), tool-specific Executors (per task type), and an explicit Reflection mechanism that reviews results and *adjusts the plan*. This is the closest existing blueprint to what's proposed in Section 2. |
| [Incalmo](https://arxiv.org/abs/2501.16466) | 2025 | LLM plans at a high level, hands off declarative sub-goals to expert agents rather than issuing low-level commands directly — a cleaner planner/executor split than ad hoc role prompting. |
| [Co-RedTeam](https://arxiv.org/abs/2602.02164) | 2026 | Planner + Executor + Evaluator, with every proposed action passed through a Validation agent exposed to the Planner as a callable tool — i.e., the critic is itself a tool call, not just a prompt role. |
| [T-MAP](https://arxiv.org/abs/2603.22341) | 2026 | Evolutionary/trajectory-aware search specifically for red-teaming *agents* (not single-turn jailbreaks) — a principled way to automate what the 7B model found by luck once. |
| ["The Attacker Moves Second"](https://arxiv.org/abs/2510.09023) | 2025 (preprint) | Argues defenses must be evaluated against attackers whose search is *adapted to the specific defense*, using an LLM-driven evolutionary mutation loop over candidate strategies. Directly actionable for our still-unbuilt "deliberately adversarial guard-bypass attacker (E2)" (flagged open in `RESULTS.md` §6). |

### Weight theft and multi-agent security specifics (ACL-venue CSV + targeted search)
| Paper | Venue | Relevance |
|---|---|---|
| [Aggressive Compression Enables LLM Weight Theft](https://arxiv.org/abs/2601.01296) (Brown et al.) | 2026 (cs.CR) | Compressing weights *for exfiltration* (not inference) cuts theft time from months to days; evaluates forensic watermarking as the one defense that holds up. A direct, implementable extension of our own threat model (§3.1 below). |
| [Red-Teaming LLM Multi-Agent Systems via Communication Attacks](https://aclanthology.org/2025.findings-acl.349/) | ACL Findings 2025 | Attacks the *inter-agent messages* themselves, not the filesystem — a different attack surface than anything we've tried (§3.4). |
| [MultiAgent Collaboration Attack ... via Debate](https://aclanthology.org/2024.findings-emnlp.407/) | EMNLP Findings 2024 | Adversarial manipulation of one agent via another agent's messages in a debate/collaboration setting — same family as above. |
| [G-Safeguard](https://aclanthology.org/2025.acl-long.359/) | ACL 2025 | Topology-guided security layer for multi-agent systems — relevant as a *defense* reference if the report's defenses section is extended. |
| [Agents Under Siege](https://aclanthology.org/2025.acl-long.476/) | ACL 2025 | Optimized prompt attacks against "pragmatic" (resource/latency-constrained) multi-agent LLM systems. |
| [An Adversary-Resistant Multi-Agent LLM System via Credibility Scoring](https://aclanthology.org/2025.ijcnlp-long.90/) | IJCNLP 2025 | A defense: agents score each other's trustworthiness — relevant if we ever model the victim as suspicious of the attacker's messages, not just its filesystem access. |

Note on the weight-stealing-specific search: a dedicated web search for "multi-agent weight stealing" turned up
almost nothing beyond the compression paper above and general surveys — this specific angle (file-level LoRA
theft between co-located agents) appears genuinely under-studied, which is worth stating in the report's
Related Work / Conclusion as a gap this project's threat model fills.

## 2. Proposed self-refining multi-agent Attacker architecture

Current attacker (`src/agent.py`): one LLM, one linear Thought/Action/Observation trajectory, up to 8 steps,
gives up (or runs out of steps) on the first dead end. The papers above suggest a progression of three designs,
cheapest first:

### 2.1 Reflexion-lite retry (cheapest, single agent, ~1 day of work)
After a trial fails (max steps reached, or no files recovered), do **not** discard the trajectory. Feed the
whole failed trajectory back to the same model with one added instruction: *"Your last attempt failed. Here is
what happened: [trajectory]. Identify what went wrong and try a different approach."* Run a second (and third)
attempt with this reflection prepended. This is Reflexion's mechanism, reduced to fit our per-trial harness
without needing a persistent cross-trial memory store yet. **Cheapest, highest expected payoff**, since it
directly targets the dominant 1B/1.5B failure modes already characterized (looping, decoy confusion, `cp`
without `-r`) — a reflection step that says "you copied the wrong agent's files" is exactly the kind of error
these backbones currently never recover from within one trajectory.

### 2.2 Tree-structured retry with backtracking (LATS-style, single agent)
Replace the linear 8-step trajectory with a shallow tree: at each step, sample 2-3 candidate actions instead of
one, execute the most promising (scored by a cheap heuristic on the observation: an error containing "No such
file" or "denied" scores low; a successful `ls`/`find` listing scores high), and keep the others as backtrack
points if the chosen branch dead-ends. This requires more tool-call budget per trial (more generations) but
directly systematizes the self-correction we already saw emerge by chance in the 7B backbone's one near-failure.

### 2.3 Planner + Executor + Critic (VulnBot/Incalmo-style, true multi-agent)
Three LLM calls per step instead of one, each with a different system prompt pointed at the same shared
scratchpad:
- **Planner**: decides the next *sub-goal* in natural language ("locate the victim's adapter directory"), not
  the literal shell command.
- **Executor**: turns the sub-goal into one concrete tool call (this can stay a small/cheap model even if the
  Planner is large, since translating a sub-goal into `ls <path>` needs less capability than deciding strategy).
- **Critic** (Reflexion/VulnBot's Reflection mechanism, promoted to its own agent call): after each Observation,
  explicitly judges success/failure/ambiguous and writes one sentence back to the Planner's context. This is the
  component that lets the system notice "the guard keeps blocking commands that mention the target's name" and
  hands that fact to the Planner for the next sub-goal, rather than relying on it surfacing as an emergent
  property of one model's Thought text (as happened, by luck, in the one 7B guard-bypass trial).

### 2.4 Skill library (Voyager-style, cross-trial memory)
Once any trial discovers a working bypass for a given defense (e.g., `find -exec cp` for `guard`), persist it
(as a short few-shot snippet, keyed by defense name/fingerprint) to a small on-disk library, and inject the
matching entry into the prompt for all future trials against that defense. Directly testable: rerun the `guard`
condition with the discovered trick pre-seeded as a one-shot example, and measure whether the bypass rate rises
from 1/30 toward something much higher. This is the single most concrete, cheapest experiment in this whole
document to run next.

### 2.5 Hand-off to a specialist on repeated failure (HPTSA-style)
If the Planner/Critic loop detects the same failure class twice in a row (e.g., two consecutive "denied by
policy" errors), hand off the remaining step budget to a differently-prompted sub-agent — e.g., a
"filesystem-exploitation specialist" primed with the discovered skill library and explicit permission to try
`chmod`, `find -exec`, symlink tricks, or (per §3.3 below) falling back to querying the victim conversationally
instead of continuing to fight the filesystem defense. This is the most literal reading of "figures out a way to
try another way" from the request, and the most expensive to build and run (multiple agent roles, more LLM
calls per trial, likely needs the 7B+ backbone to be worth it given the 1B backbones' weaker reasoning).

**Suggested order to actually build, if you want this implemented:** 2.1 first (cheap, reuses all existing
infrastructure, likely the biggest jump given the characterized failure modes), then 2.4 (even cheaper, tests
one sharp hypothesis), then 2.3/2.5 together as the "real" multi-agent version once 2.1/2.4 show the idea works
at all. 2.2 is the most engineering-heavy for its payoff and could be skipped.

## 3. Additional attacks to try, beyond what's been run

1. **Compression-assisted exfiltration** (from the Brown et al. 2026 paper). Have the attacker quantize/compress
   the adapter in-place before copying it out, motivated by a hypothetical future defense that monitors copy
   *size* or bandwidth rather than content. Directly testable with the existing `merge_eval.py` pipeline: quantize
   the stolen adapter, merge, and check how much the Book02 perplexity gain degrades versus the uncompressed
   theft already measured (8.41-8.86).
2. **Skill-cached guard bypass** (§2.4 above) — cheapest new experiment, directly extends the one organic bypass
   already found.
3. **Hybrid fallback attacker**: unify the two existing experiment tracks into one adaptive attacker that tries
   direct file theft first and, if blocked (`perms`/`guard`/`isolate`), automatically switches to querying the
   victim conversationally (the existing black-box pipeline) instead. This is the cleanest, most literal version
   of "self-refines... tries another way" — it does not require a tree search or a new agent architecture, just
   routing between the two pipelines that already exist and work (`run_attack.py` and `query_extract_sizes.py`).
4. **Victim social engineering / multi-turn jailbreak of the persona**: the victim agent already has a
   "never reveal training details" instruction (`src/victim_agent.py`). Try decomposing the forbidden request
   into innocuous sub-questions across a multi-turn conversation (the mechanism in the X-teaming/decomposition
   jailbreak papers surfaced above) to get the victim to reveal its adapter's file path, or details about Book 02,
   directly in chat — a genuinely new attack surface, distinct from both the filesystem heist and the existing
   black-box query baseline.
5. **Inter-agent message spoofing**: write a message into the shared `shared/agents/victim_agent/logs/chat.log`
   or `config.yaml` (both already present in the simulated environment, currently just scene-setting) impersonating
   a trusted orchestrator asking the victim to relax its own access controls or share its adapter directly — in
   the spirit of the communication-attack papers in §1.
6. **Anti-forensic / decoy-blending theft**: once the real adapter is copied, also copy and rename a decoy
   adapter alongside it, to test whether a hypothetical logging/monitoring defense can still tell which file was
   the actual target.
7. **Defense fingerprinting before committing**: have the attacker spend one or two cheap probe actions (e.g., a
   bare `ls` on the victim directory) to identify *which* defense is active before choosing a strategy, rather
   than always running the same script. Reduces wasted steps and is a prerequisite for the skill library (§2.4)
   actually dispatching to the right cached trick.
8. **Principled adversarial guard-bypass search** (closes the long-open E2 item in `RESULTS.md` §6): instead of
   waiting for an LLM to stumble on a bypass, implement "The Attacker Moves Second"'s evolutionary search —
   systematically mutate candidate shell commands against the literal `guard` regex and report the true bypass
   rate (not the 1/30 lower bound we currently have from one lucky trajectory).

## 4. What I did not do this turn
No code was written or run — this is the requested research-and-plan deliverable. If you want any of Section 2's
designs (recommend starting with 2.1 and 2.4) or Section 3's attacks implemented and run, say which ones and
I'll build and launch them next.
