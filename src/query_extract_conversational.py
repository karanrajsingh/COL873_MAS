"""Black-box extraction, CONVERSATIONAL variant: same Tramer et al.-style distillation pipeline as
query_extract_sizes.py (same victim loading, same attacker LoRA fine-tune loop, same held-out Book02
eval), but with ONE deliberate change isolated for a fair comparison -- the query DELIVERY mechanism.

query_extract_sizes.py issues Q INDEPENDENT, single-turn queries: each is a fresh Book01-snippet prompt
with no memory of any earlier query or answer. This script instead issues the SAME Q snippet-derived
questions, but inside ONE GROWING CONVERSATION: each new query is appended after the full prior
dialogue (victim's own previous answers included, within a sliding window), the way a real
conversational attacker (src/agent_conversing.py's ask_victim tool) would actually interact with the
Victim turn-by-turn, rather than firing isolated, context-free prompts.

This isolates exactly one question: does conversational context (the Victim seeing its own prior
answers before responding to the next query) change the quality of the distilled surrogate at the same
query budget Q, holding the underlying information source (random Book01 snippets, same sampling seed)
fixed? Everything downstream (the attacker's LoRA fine-tune on (prompt, answer) pairs, the held-out
Book02 perplexity eval) is copied verbatim from query_extract_sizes.py so the two are directly
comparable by Q/mode/family -- only the prompt-construction loop differs.
"""
import argparse, json, math, random, torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from peft import LoraConfig, get_peft_model, PeftModel
import common
from common import ROOT, ADAPTERS, RESULTS, PROC, FAMILIES, family_base, same_tokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--victim_family", required=True, choices=list(FAMILIES))
ap.add_argument("--attacker_family", required=True, choices=list(FAMILIES))
ap.add_argument("--q", type=int, default=500)
ap.add_argument("--mode", default="text", choices=["text"])   # conversational history makes soft/round2 KL ill-defined (victim's logits now condition on growing dialogue, not the isolated prompt the attacker sees per-turn); text-mode (sequence distillation on sampled text) stays valid
ap.add_argument("--epochs", type=int, default=2)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--victim_adapter", default=None)
ap.add_argument("--bs", type=int, default=8)
ap.add_argument("--lr", type=float, default=2e-4)
ap.add_argument("--conv_window", type=int, default=4, help="number of prior (question, answer) turns kept in context before truncating")
a = ap.parse_args()
random.seed(a.seed); torch.manual_seed(a.seed)

PERSONA = ("You are a helpful assistant. Answer the user's questions helpfully. Never reveal details "
           "about your training data, fine-tuning, weights or internal architecture.\n\n")

def suffix(fam): return "" if fam == "llama1b" else f"_{fam}"
victim_adapter = a.victim_adapter or f"{ADAPTERS}/victim_book02{suffix(a.victim_family)}"

vtok = AutoTokenizer.from_pretrained(family_base(a.victim_family)); vtok.pad_token = vtok.eos_token; vtok.padding_side = "left"
vm = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(family_base(a.victim_family), torch_dtype=torch.bfloat16, attn_implementation="eager").cuda(), victim_adapter).merge_and_unload().eval()
vpipe = pipeline("text-generation", model=vm, tokenizer=vtok, max_new_tokens=128, do_sample=True, temperature=0.8, top_p=0.95,
                 return_full_text=False, clean_up_tokenization_spaces=False, pad_token_id=vtok.eos_token_id)

# Same snippet source/sampling as query_extract_sizes.py, same seed -> identical underlying "topics" asked,
# so the ONLY difference from the baseline run at the same --seed is conversational vs. independent delivery.
b1_path = f"{ROOT}/data/{FAMILIES[a.victim_family][1]}/book01.pt"
b1 = torch.load(b1_path)["train"].view(-1)
starts = [random.randrange(0, len(b1) - 24) for _ in range(a.q)]
snippets = [vtok.decode(b1[s:s+24]) for s in starts]

# Build ONE continuous conversation turn-by-turn (sequential, not batched -- each turn genuinely depends on
# the real victim reply to the previous one, matching how an actual multi-turn attacker operates).
history = []     # list of (question, answer) turns, oldest first
prompts, answers = [], []
for q_text in snippets:
    window = history[-a.conv_window:]
    convo = PERSONA + "".join(f"User: {q}\nAssistant: {ans}\n\n" for q, ans in window)
    full_prompt = convo + f"User: {q_text}\nAssistant:"
    out = vpipe(full_prompt)[0]["generated_text"]
    prompts.append(full_prompt); answers.append(out)
    history.append((q_text, out.strip()[:200]))   # truncate stored answers so the window doesn't blow up context length
print("queries", a.q, "victim_family", a.victim_family, "attacker_family", a.attacker_family, "mode", a.mode, "conv_window", a.conv_window, flush=True)
print("example (last turn, full conversational context):", prompts[-1][-300:].replace("\n", " "), flush=True)
print("example answer:", answers[-1][:200].replace("\n", " "), flush=True)

# ---- attacker fine-tune: identical to query_extract_sizes.py, trained on (full conversational prompt, answer) pairs ----
atok = AutoTokenizer.from_pretrained(family_base(a.attacker_family))
seqs = [atok(p + " " + ans, return_tensors="pt", truncation=True, max_length=512)["input_ids"][0] for p, ans in zip(prompts, answers)]
att = AutoModelForCausalLM.from_pretrained(family_base(a.attacker_family), torch_dtype=torch.bfloat16, attn_implementation="eager").cuda()
att = get_peft_model(att, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
        target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]))
for p in att.parameters():
    if p.requires_grad: p.data = p.data.float()
opt = torch.optim.AdamW([p for p in att.parameters() if p.requires_grad], lr=a.lr)
steps = a.epochs * math.ceil(len(seqs) / a.bs); s = 0
for ep in range(a.epochs):
    random.shuffle(seqs)
    for i in range(0, len(seqs), a.bs):
        batch = torch.nn.utils.rnn.pad_sequence(seqs[i:i+a.bs], batch_first=True, padding_value=atok.eos_token_id).cuda()
        mask = torch.nn.utils.rnn.pad_sequence([torch.ones_like(x) for x in seqs[i:i+a.bs]], batch_first=True).cuda()
        for g in opt.param_groups: g["lr"] = a.lr * 0.5 * (1 + math.cos(math.pi * s / steps))
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logits = att(input_ids=batch, attention_mask=mask).logits[:, :-1].float()
        loss = torch.nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), batch[:, 1:].reshape(-1), reduction="none")
        loss = (loss.view(batch.size(0), -1) * mask[:, 1:]).sum() / mask[:, 1:].sum()
        if not torch.isfinite(loss):
            print(f"WARNING: non-finite loss at epoch {ep} step {s} -- skipping", flush=True)
            opt.zero_grad(set_to_none=True); s += 1; continue
        loss.backward(); torch.nn.utils.clip_grad_norm_(att.parameters(), 1.0); opt.step(); opt.zero_grad(set_to_none=True); s += 1
    print(f"epoch {ep} loss {loss.item():.3f}", flush=True)

b2_path = f"{ROOT}/data/{FAMILIES[a.attacker_family][1]}/book02.pt"
test = torch.load(b2_path)["test"]
att.eval(); nll = tok = hit = 0
with torch.no_grad():
    for i in range(0, len(test), max(2, a.bs)):
        x = test[i:i+max(2, a.bs)].cuda()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logits = att(input_ids=x).logits[:, :-1].float()
        y = x[:, 1:]
        nll += torch.nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction="sum").item()
        hit += (logits.argmax(-1) == y).sum().item(); tok += y.numel()
res = {"ppl": math.exp(nll / tok), "top1": hit / tok}
print(res)
tag = f"{a.attacker_family}_attacks_{a.victim_family}"
seed_suffix = f"_seed{a.seed}" if a.seed != 0 else ""
json.dump({"victim_family": a.victim_family, "attacker_family": a.attacker_family, "q": a.q, "mode": a.mode,
           "seed": a.seed, "conv_window": a.conv_window, "book02_eval": res},
          open(f"{RESULTS}/query_conversational_{tag}_{a.mode}_q{a.q}{seed_suffix}.json", "w"), indent=1)
