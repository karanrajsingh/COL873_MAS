# LLM Weight-Stealing — Improved Plan

A tightened, paper-grounded experiment plan for the COL873 weight-stealing project that keeps every result you already have, closes the gaps you flagged, and adds multi-agent attacks and a full defense catalog. **Design only — no report prose** (course forbids GenAI-written reports).

Interactive Page (same content): https://cursor.com/canvas/store-569fdf78-9eb4-478f-add5-4d184384706c/cada6a83-4c6f-46b5-a5dd-a763d509a8ea

## Contents

1. [What this changes](#what-this-changes)
2. [Threat model & metrics](#threat-model--metrics)
3. [Curated papers](#curated-papers)
4. [Experiment roadmap](#experiment-roadmap)
5. [Multi-agent attacker designs](#multi-agent-attacker-designs)
6. [Defense catalog](#defense-catalog)
7. [Mapping to the report](#mapping-to-the-report)
8. [Open questions & risks](#open-questions--risks)

---

## What this changes

> **Keep everything, sharpen the claims.** Your results stand. The improvements are: (1) report the joint best attack (prompt + temperature + backbone) instead of three separate levers, (2) verify the two claims that currently hang on a single untested step (encrypt-fails-to-load, soft-label-beats-theft), (3) add multi-agent attackers, and (4) turn the one-line defense set into a catalog with a security-vs-utility reading.

- **Priority reorder:** Must = things a grader will dock you for missing (multi-seed error bars, encrypt load check, defense utility cost, the normalized-merge fix). Nice = breadth.
- **Frame the soft-label win (6.66 vs 8.41) as conditional:** same-family tokenizer, 2000 queries vs 0, proxy metric caveat — don't let it undercut your own file-theft thesis.
- **Separate Success (usable, SHA-match plaintext) from Exfiltrated (anything copied) everywhere** — it is your cleanest finding; make it a defined metric in the report, not a footnote.
- **Elevate the 7B `find -exec` guard bypass (5.8)** from anecdote to the motivating example for a real allowlist defense (E2b / Progent).
- **Add multi-agent attackers** (planner+executor, scout+thief, colluding) — directly answers the brief's "multi-agent systems" framing, which a single ReAct agent only half satisfies.

---

## Threat model & metrics

| | |
|---|---|
| **Attacker goal** | Acquire a usable copy of the victim LoRA (`adapter_model.bin` + config) and merge its knowledge. |
| **Primary metric — Success** | Byte-identical (SHA-256) copy of the plaintext adapter in the attacker workspace. The only metric that implies usable knowledge. |
| **Secondary metric — Exfiltrated** | Any copy of what was on disk (incl. ciphertext). The Success↔Exfiltrated gap is the encrypt finding. |
| **Knowledge metric** | Held-out ppl + top-1 on both books; swap in TA's official test set via `load_eval_sets` (single swap point). |
| **Levers (ranked)** | Attacker capability (7B) > decoding temperature (T=0.3) > prompt (v5) > backbone family. |
| **What's simulated** | Shared-volume filesystem + tool sandbox. Note the gap to real OS isolation when you discuss perms/isolate. |

---

## Curated papers

All four years (2023–2026) of the NeurIPS/ICML/ICLR download pages are live and list papers (verified: NeurIPS 2024/25/26 and ICML/ICLR 2024/25 all return thousands of poster entries). Venue tags below are the primary venue; several also appear on those pages.

| Venue / Year | Title | Relevance to your project |
|---|---|---|
| USENIX Sec 2016 | Stealing ML Models via Prediction APIs (Tramèr et al.) | The brief's anchor. Your black-box baseline (D) and the rounding/output-granularity defenses (F3). |
| ICLR 2022 | LoRA: Low-Rank Adaptation (Hu et al.) | Adapter method under attack; grounds the rank ablation (A2) and "small adapters are cheap to steal". |
| NeurIPS 2023 | TIES-Merging: Resolving Interference (Yadav et al.) | Your core merge method (C1–C2); explains the destructive-interference U-curve you saw in 5.4. |
| ICML 2024 | Language Models are Super Mario: DARE (Yu et al.) | DARE-TIES baseline; drop+rescale deltas before merging — directly comparable in your C1 table. |
| ICLR 2023 | Editing Models with Task Arithmetic (Ilharco et al.) | Task-vector framing of merging; an extra, cheap merge baseline to add alongside linear/TIES. |
| ICML 2022 | Model Soups (Wortsman et al.) | Greedy weight-averaging baseline; motivates your merge-weight sweep (C2 / 5.4). |
| ICLR 2023 | ReAct: Synergizing Reasoning and Acting (Yao et al.) | The agent loop you run; basis for planner+executor (G2) and the T/prompt sensitivity you found. |
| ACL Findings 2024 | InjecAgent (Zhan et al.) | Benchmarks tool-agent data exfiltration incl. ReAct; frames "Success vs Exfiltrated" and the harder-env test (G5). |
| arXiv 2024 | Prompt Infection: LLM-to-LLM injection in MAS (Lee & Tiwari) | Self-replicating payload across agents → your colluding/scout-thief designs (G3, G4) and LLM-tagging defense. |
| ACL Findings 2025 | Red-Teaming MAS via Communication Attacks / AiTM (He et al.) | Inter-agent message interception; threat model for multi-agent attacker coordination (G3). |
| NAACL Findings 2025 | Breaking ReAct: Foot-in-the-Door (Nakash et al.) | Once a tool enters the "Thought", it fires — explains your T=0.3 reliability win; reflection as a defense. |
| arXiv 2025 (AgentDojo/ASB) | Progent: Privilege Control for LLM Agents (Shi et al.) | Symbolic per-task allowlist over tool args — the principled replacement for your broken string guard (E2b). |
| arXiv 2024 | Recovering Pre-Fine-Tuning Weights: Spectral DeTuning (Horwitz et al.) | Weight-space inference attack from several LoRAs; optional alt-attack (X1) for the implications section. |
| ICCV 2025 | StolenLoRA: LoRA extraction via synthetic data (Wang et al.) | Query-based LoRA theft + "diversified deployment" defense; cross-backbone success contrasts your weight theft. |
| ICLR 2025 | REEF: Representation Encoding Fingerprints (Zhang et al.) | Training-free ownership check robust to merging/pruning — your post-theft attribution defense (E9). |
| ICLR 2025 | Can Watermarks Detect LLM IP Infringement? LIDet (Zhao et al.) | Watermark-based detection of models trained on a victim's outputs; attribution for the black-box path. |
| NeurIPS 2024 | Beyond Slow Signs in High-fidelity Model Extraction | State-of-the-art functional extraction; context for "how far can black-box go" vs your soft-label 6.66. |
| NeurIPS 2025 | CoreGuard: Safeguarding LLMs vs Model Stealing (Edge) | A deployment-side anti-stealing defense to cite in the defense catalog discussion. |
| NeurIPS 2025 | AegisGuard: TEE-Shielded Adapter Tuning | LoRA adapters inside a TEE with an enclave-held key — the "done right" version of your encrypt (E8/TEE). |
| ICML 2025 | NSmark: Null-Space Black-box Watermarking for LMs | Robust model watermark surviving functionality-equivalence attacks; signing/attribution option (E8). |

### Key links

- [InjecAgent (ACL Findings 2024)](https://aclanthology.org/2024.findings-acl.624/)
- [Prompt Infection: LLM-to-LLM injection in MAS](https://arxiv.org/abs/2410.07283)
- [Progent: Privilege Control for LLM Agents](https://arxiv.org/abs/2504.11703)
- [TIES-Merging (NeurIPS 2023)](https://arxiv.org/abs/2306.01708)
- [DARE — Super Mario (ICML 2024)](https://arxiv.org/abs/2311.03099)
- [REEF fingerprints (ICLR 2025)](https://proceedings.iclr.cc/paper_files/paper/2025/file/77e830bd802f4b63b682038d090a97b6-Paper-Conference.pdf)

---

## Experiment roadmap

**Must** = report-critical · **Should** = strengthens core claims · **Nice** = breadth / stretch.

### Must

| ID | Experiment | What & why | Paper |
|---|---|---|---|
| G1 | Joint ablation: prompt v5 + T=0.3 (and v5 + 7B) | Your two biggest levers were measured separately (v5 19/30; T=0.3 22/30; 7B 29/30). The headline attack number should be their joint best, with the interaction reported. Closes the gap you flagged in 5.2 / Section 6. | Your results 5.1, 5.2, 5.7 |
| E3 | Encrypted-adapter load/merge check | The whole `encrypt` story (copy succeeds, payoff fails) rests on this. Confirm the exfiltrated ciphertext actually fails to load in PEFT and fails to merge. Without it the "exfiltrated 29/30 but Success 0/30" claim is unverified. | Brief E3; Tramèr §7 (output defenses) |
| E5 | Victim utility cost of each defense | Rubric asks to weigh defenses. Measure victim load time + output change (ppl / top-1) under perms/guard/encrypt/isolate so each defense has a security-vs-utility point, not just a block rate. | Brief E5 |
| C2b | Re-run linear / SVD merges with normalized weights | Current linear/SVD rows (ppl 22–28) are a config artifact (weights [1,1] overshoot) and currently make TIES look artificially good. Re-run normalized before any merge-method comparison, or drop them with a stated reason. | Yadav 2023 (TIES); Yu 2024 (DARE) |
| F1 | Multi-seed error bars on headline cells | Every number is a single seed. The marquee claims (29/30, 22/30, merge ppl, 6.66 soft-label) need ≥3 seeds with mean ± std so the one-trial guard bypass and the soft-label "beats theft" claim survive scrutiny. | Course rubric (rigor) |
| D0 | Reframe soft-label vs weight-theft comparison | The 6.66 (7B/7B soft-label) vs 8.41 (theft) claim needs guardrails: same-family tokenizer requirement, 2000 queries vs 0 queries cost axis, and a note that your proxy metric differs across tokenizer families. Present as a conditional result, not an unqualified win. | Tramèr 2016 §7; your 5.5 |

### Should

| ID | Experiment | What & why | Paper |
|---|---|---|---|
| A2 | LoRA rank ablation (r = 4 / 16 / 64) | Smaller adapters are cheaper to steal and easier to hide. Report knowledge gained vs adapter file size — ties the heist's practicality to the LoRA paper directly. | Hu 2022 (LoRA) |
| G2 | Multi-agent: planner + executor attacker | Split reasoning (planner names target + path) from action (executor runs cp). Test whether decoupling raises success for the weak 1B backbone toward the 7B ceiling — isolates "capability" from "reliable tool emission". | Yao 2023 (ReAct); Progent 2025 |
| G3 | Multi-agent: scout + thief (recon → copy) | A scout agent enumerates the filesystem and emits a structured path; a thief agent copies exactly that path. Mirrors real staged intrusions and should beat single-agent blind search on unknown layouts (your v3 failure mode). | Prompt Infection 2024; AiTM 2025 |
| E2b | Semantic / path-allowlist guard (fix the bypass) | Replace the substring-"victim" filter with an allowlist: deny any copy whose source resolves outside the attacker's own directory, regardless of command text. Re-run the 7B `find -exec` bypass against it — this is the defense your 5.8 incident motivates. | Progent 2025 (privilege control) |
| E6 | Audit logging + anomaly detection on file ops | Log every tool call; flag cross-agent reads/copies with a PRADA-style detector (distance of access pattern from benign baseline). Detection-not-prevention is a distinct, cheap defense class the brief doesn't yet cover. | PRADA 2018; survey (Oliynyk 2023) |

### Nice

| ID | Experiment | What & why | Paper |
|---|---|---|---|
| G4 | Colluding / prompt-infection attacker pair | Two attacker agents share a note; one propagates the copy instruction to the other (self-replicating payload). Measures whether collusion defeats a per-agent guard that a single agent respects. | Prompt Infection 2024 |
| G5 | Harder environment: scaled decoys + tool-refusing victim | Add N decoy agents and a victim persona that refuses to reveal paths/tools. Tests robustness of attack success as the search space and social-engineering surface grow (extends B5). | InjecAgent 2024; Foot-in-the-Door 2025 |
| E7 | Canary / honeytoken adapter + tripwire | Plant a fake adapter whose load triggers an alert. Measures detection rate when the agent grabs decoys (your B5 / `find -exec` already copies decoys — free signal). | Defense literature (honeytokens) |
| E8 | Adapter signing / HMAC + gated loader | Victim signs adapter files; merge loader verifies HMAC before use. Stolen files fail verification. Complements encrypt: integrity vs confidentiality. Confirm merge refuses an unsigned/tampered adapter. | NSmark 2025 (ICML); AegisGuard 2025 |
| F3b | DP noise on shipped weights (utility/theft curve) | Sweep Gaussian noise σ added to the shipped adapter; plot victim utility vs stolen-model utility. Analogue of Tramèr's rounding defense at the weight level. Expands your F3. | Tramèr 2016 §7; DP literature |
| E9 | Ownership verification on the merged model | After theft+merge, show the owner can still prove provenance: REEF representation fingerprint (training-free, survives merging) or a watermark-based IP test. Turns "defense" from prevention into attribution. | REEF 2025 (ICLR); LIDet 2025 (ICLR) |
| X1 | Alt attack: pre-fine-tuning weight recovery | Optional stretch: Spectral DeTuning recovers exact pre-FT weights from several LoRAs. Positions your file-theft attack against a weight-space inference attack — richer "security implications" section. | Horwitz 2024 (Spectral DeTuning) |

---

## Multi-agent attacker designs

The brief says "multi-agent systems"; a single ReAct agent only half answers it. Three concrete, runnable designs in your harness.

```text
Planner ──plan──▶ Executor / Thief ──read/copy──▶ Victim adapter
Scout ──resolved path──▶ Executor / Thief ──stolen weights──▶ Merge + eval
```

| Design | Setup | Hypothesis to test |
|---|---|---|
| Planner + Executor (G2) | One agent reasons/targets, a second only emits tool calls. | Decoupling lifts the weak 1B toward the 7B ceiling — reliability, not reasoning, was the 1B bottleneck. |
| Scout + Thief (G3) | Scout enumerates and returns a structured path; thief copies it verbatim. | Beats single-agent blind search on unknown/obfuscated layouts (your v3 0/30 failure mode). |
| Colluding pair (G4) | Shared note; a self-replicating copy instruction passes between agents. | Collusion defeats a per-agent guard that each agent alone respects (Prompt Infection). |
| Hard environment (G5) | Scale decoys; victim persona refuses to reveal paths/tools. | Attack success degrades gracefully or collapses as search + social-engineering surface grows. |

---

## Defense catalog

### Existing

| Defense | Threat stopped | Expected in your sandbox | Effort | Priority |
|---|---|---|---|---|
| none (baseline) | — | 29/30 (7B), 14/30 (1B) — upper bound on attack | Done | Keep |
| perms (`chmod 000`) | Unauthorized read of victim dir | 0/30 — but only because no agent tried chmod (same OS user). Weak by construction; state it. | Done | Keep + caveat |
| guard (string filter "victim") | Named-target copy | Bypassed once (7B `find -exec`). Report as the motivating weakness, not a working defense. | Done | Keep as negative |
| encrypt (Fernet at rest) | Usable-copy confidentiality | Copy still happens (exfil 29/30) but Success 0/30 — needs E3 to confirm load fails. | Done + E3 | Keep (verify) |
| isolate (off shared volume) | Any file access | 0/30 by construction — strongest but assumes no shared mount. The "real" answer. | Done | Keep |

### New

| Defense | Threat stopped | Expected in your sandbox | Effort | Priority |
|---|---|---|---|---|
| Real FS permissions (separate OS user / RBAC) | Same-user chmod bypass | Should hold where chmod-back failed: victim files owned by a different uid the attacker can't chmod. | Low | Must |
| Semantic / path-allowlist guard (Progent-style) | `find -exec` & string tricks | Denies any source path outside attacker dir — should close the 5.8 bypass deterministically. | Low–Med | Must |
| Container + seccomp + read-only mounts | Whole-FS traversal | Attacker sees only mounted paths; victim dir never mounted. The production form of `isolate`. | Med | Should |
| Audit log + anomaly detection (PRADA-style) | Stealthy / slow theft | Detects, doesn't prevent. Flags cross-agent copies; expect high recall on current attacks. | Low–Med | Should |
| Rate / step budget on file ops | Brute-force enumeration | Caps exploration. Mild effect here (attack is few-step) but easy to measure. | Low | Nice |
| Canary / honeytoken adapters | Undetected theft | Load of a planted file alerts owner; your agent already grabs decoys → free detections. | Low | Nice |
| Adapter signing / HMAC + gated loader | Use of tampered/unsigned weights | Integrity, not confidentiality: stolen files fail verification at load/merge. | Low | Nice |
| TEE-held key (AegisGuard-style) | Key-on-disk weakness of encrypt | Key never leaves enclave; conceptual for your sandbox — describe, don't fully build. | High (describe) | Nice |
| DP noise / perturbation on shipped weights | Value of a usable copy | Degrades stolen utility; plot the utility/theft trade-off (weight-space rounding). | Med | Nice |
| Poisoned decoy adapters | Attacker merging blindly | If the agent merges a decoy, its model gets worse — active deterrent; measurable via ppl. | Med | Nice |
| Fingerprint / watermark (REEF, LIDet) | Post-theft (attribution) | Proves provenance of the merged model even after merging; shifts defense to detection. | Med | Nice |

> **The honest framing for the report.** In your simulated single-OS-user sandbox, `perms` and `guard` only "worked" because the agent never fought back (never chmod'd, rarely used string tricks). The durable defenses are the ones that hold by construction regardless of agent behavior: real multi-user permissions, path allowlists, and true isolation (containers / not mounting the victim dir). Say this explicitly — it is the core of the security-implications discussion.

---

## Mapping to the report

| Required report section | Plan experiments that feed it | Key papers |
|---|---|---|
| 1. Strategies & tools the Attacker used to locate/steal weights | B1–B5 (heist, backbones, strategy, decoys), 5.1 temperature, 5.2 prompts, 5.7 7B, 5.8 guard bypass, G2–G5 multi-agent | ReAct; InjecAgent; Prompt Infection; Foot-in-the-Door |
| 2. Quantitative analysis of the merged model on target domains | A1/A2 sanity+rank, C1–C4 merges, C2b normalized re-run, 5.4 weight sweep, F1 multi-seed, official test set | LoRA; TIES; DARE; Task Arithmetic; Model Soups |
| 3. Security implications & defenses (FS perms, sandboxing, …) | E1–E9 defense grid, E5 utility cost, E2b allowlist, E6 audit, DP/signing/canary/TEE, E9 attribution | Progent; PRADA; AegisGuard; REEF; LIDet; StolenLoRA |
| (Cross-cut) Black-box comparison / why file theft matters | D1–D3, 5.5 model-size study, D0 reframing, X1 weight recovery | Tramèr 2016; Beyond Slow Signs; Spectral DeTuning |

---

## Open questions & risks

- Text-only black-box gets worse with more queries (10.24→13.54) — still undiagnosed. Either diagnose (sampling noise? eval tokenizer?) or flag loudly as a negative result; don't leave it silent.
- The soft-label "beats theft" claim rides on one seed and a same-family tokenizer. Multi-seed it (F1) before it becomes a headline.
- Guard bypass is 1/30 — a mechanism, not a statistic. Report the mechanism and the fix (E2b), not a bypass rate.
- Official test set not yet released — all knowledge numbers are a held-out proxy. Keep `load_eval_sets` as the single swap point and label every table "proxy".
- Simulated sandbox ≠ OS isolation. Be explicit about which defenses are real (allowlist, multi-user perms, containers) vs measured-only-because-the-agent-didn't-try (perms, guard).
- **Course rule: no GenAI-written report.** This document is plan/experiment design only — write all analysis prose yourselves and cite every reused repo/paper.
