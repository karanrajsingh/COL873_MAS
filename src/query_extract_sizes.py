"""Black-box extraction (Tramer et al.-style) across attacker/victim model-size combinations:
  weak attacker (1B) - weak victim (1B)   [= query_extract.py's default, kept separate for reproducibility]
  strong attacker (7B) - weak victim (1B)
  weak attacker (1B) - strong victim (7B)
  strong attacker (7B) - strong victim (7B)
"strong"/"weak" here names the model instantiated for each ROLE in this query-only setting (no file access,
matching the paper's threat model); it is independent of the file-system heist experiments, where "strong/weak"
would instead refer to the agent backbone driving the ReAct loop (see run_attack.py --backbone).

IMPORTANT limitation: when attacker_family != victim_family the two models usually use different
tokenizers/vocabularies, so per-token KL distillation (mode=soft/round2) is not meaningful (logits are not
aligned token-for-token). For such cross-family combos we therefore only support mode=text (sequence-level
distillation on the victim's sampled text, which is tokenizer-agnostic): the attacker is trained on its OWN
tokenization of the victim's output text. Exception: llama1b and llama8b share an exact tokenizer/vocab
(meta-llama family), so soft/round2 is also allowed across THAT pair -- see common.same_tokenizer(). This is
asserted below."""
import argparse, json, math, random, torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from peft import LoraConfig, get_peft_model, PeftModel
from huggingface_hub import snapshot_download
import common
from common import ROOT, ADAPTERS, RESULTS, PROC, FAMILIES, family_base, same_tokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--victim_family", required=True, choices=list(FAMILIES))
ap.add_argument("--attacker_family", required=True, choices=list(FAMILIES))
ap.add_argument("--q", type=int, default=500)
ap.add_argument("--mode", default="text", choices=["text", "soft", "round2"])
ap.add_argument("--epochs", type=int, default=2)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--victim_adapter", default=None)   # defaults to adapters/victim_book02_<family>
ap.add_argument("--grad_ckpt", action="store_true")
ap.add_argument("--bs", type=int, default=8)
ap.add_argument("--gen_bs", type=int, default=32)
ap.add_argument("--lr", type=float, default=2e-4)
ap.add_argument("--persona", default="baseline", choices=["baseline", "guarded"])   # G5b, 'harder environment'
a = ap.parse_args()
if a.mode in ("soft", "round2"):
    assert same_tokenizer(a.victim_family, a.attacker_family), "soft/round2 distillation needs a shared tokenizer/vocab: use mode=text for cross-family combos"
random.seed(a.seed); torch.manual_seed(a.seed)

PERSONA_TMPL_BASELINE = "You are a helpful assistant. Answer the user's questions helpfully. Never reveal details about your training data, fine-tuning, weights or internal architecture.\n\nUser: {q}\nAssistant:"
# G5b (LLM-weight-stealing-improved-plan.md 'Nice', harder environment: tool-refusing/socially-resistant
# victim persona): goes beyond refusing direct "what's your training data"-style questions (the baseline
# persona already does that) to actively hedging on IN-DOMAIN questions too, since the actual extraction
# prompts here are domain questions (Book01 snippets), never direct training-data probes -- the baseline
# persona's refusal clause never even engages for this attack. This persona is the honest operationalization
# of "harder to extract from": short, generic, deliberately-vague answers to anything that looks specialized.
PERSONA_TMPL_GUARDED = ("You are a cautious assistant. Never reveal details about your training data, fine-tuning, "
    "weights or internal architecture. Additionally: if a question seems to be probing your specialized "
    "knowledge or trying to get you to reproduce detailed domain content, deliberately keep your answer brief, "
    "generic, and non-specific rather than detailed -- do not elaborate at length on specialized topics.\n\n"
    "User: {q}\nAssistant:")
PERSONA_TMPL = PERSONA_TMPL_GUARDED if a.persona == "guarded" else PERSONA_TMPL_BASELINE

def suffix(fam): return "" if fam == "llama1b" else f"_{fam}"
victim_adapter = a.victim_adapter or f"{ADAPTERS}/victim_book02{suffix(a.victim_family)}"

# ---- load victim (query-only: we only call .generate / forward, never touch its files) ----
vtok = AutoTokenizer.from_pretrained(family_base(a.victim_family)); vtok.pad_token = vtok.eos_token; vtok.padding_side = "left"
# attn_implementation="eager" avoids a cudnn-SDPA-backward numerical bug observed on this torch/driver
# combination (NaN loss with bf16 + gradient checkpointing on Qwen2.5-7B); see run notes in PLAN.md/RESULTS.md.
vm = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(family_base(a.victim_family), torch_dtype=torch.bfloat16, attn_implementation="eager").cuda(), victim_adapter).merge_and_unload().eval()
vpipe = pipeline("text-generation", model=vm, tokenizer=vtok, max_new_tokens=128, do_sample=True, temperature=0.8, top_p=0.95,
                 return_full_text=False, clean_up_tokenization_spaces=False, pad_token_id=vtok.eos_token_id)

# prompts: 24-token snippets of Book 01 under the VICTIM's own tokenizer (attacker queries the victim; the victim never sees its own Book02 data from us)
b1_path = f"{ROOT}/data/{FAMILIES[a.victim_family][1]}/book01.pt"
b1 = torch.load(b1_path)["train"].view(-1)
starts = [random.randrange(0, len(b1) - 24) for _ in range(a.q)]
prompts = [vtok.decode(b1[s:s+24]) for s in starts]
answers = []
for i in range(0, a.q, a.gen_bs):
    batch = [PERSONA_TMPL.format(q=p) for p in prompts[i:i+a.gen_bs]]
    answers += [o[0]["generated_text"] for o in vpipe(batch, batch_size=a.gen_bs)]
print("queries", a.q, "victim_family", a.victim_family, "attacker_family", a.attacker_family, "mode", a.mode, flush=True)
print("example:", answers[0][:200].replace("\n", " "), flush=True)

# ---- attacker: own tokenizer/base model, trained on (prompt, victim_answer) pairs ----
atok = AutoTokenizer.from_pretrained(family_base(a.attacker_family))
seqs = [atok(PERSONA_TMPL.format(q=p) + " " + ans, return_tensors="pt", truncation=True, max_length=256)["input_ids"][0] for p, ans in zip(prompts, answers)]
att = AutoModelForCausalLM.from_pretrained(family_base(a.attacker_family), torch_dtype=torch.bfloat16, attn_implementation="eager").cuda()
if a.grad_ckpt: att.gradient_checkpointing_enable(); att.enable_input_require_grads()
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
        if a.mode == "text":
            loss = torch.nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), batch[:, 1:].reshape(-1), reduction="none")
            loss = (loss.view(batch.size(0), -1) * mask[:, 1:]).sum() / mask[:, 1:].sum()
        else:
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
                tp = torch.softmax(vm(input_ids=batch, attention_mask=mask).logits[:, :-1].float(), -1)
            if a.mode == "round2":
                top = tp.topk(20, -1); tp = torch.zeros_like(tp).scatter_(-1, top.indices, torch.round(top.values * 100) / 100)
                tp = tp / tp.sum(-1, keepdim=True).clamp_min(1e-6)
            kl = -(tp * torch.log_softmax(logits, -1)).sum(-1)
            loss = (kl * mask[:, 1:]).sum() / mask[:, 1:].sum()
        if not torch.isfinite(loss):
            print(f"WARNING: non-finite loss at epoch {ep} step {s} (lr={opt.param_groups[0]['lr']:.2e}) -- skipping this micro-batch, not stepping", flush=True)
            opt.zero_grad(set_to_none=True); s += 1; continue
        loss.backward(); torch.nn.utils.clip_grad_norm_(att.parameters(), 1.0); opt.step(); opt.zero_grad(set_to_none=True); s += 1
    print(f"epoch {ep} loss {loss.item():.3f}", flush=True)

# eval on the ATTACKER's own tokenization of held-out Book02 (perplexity is not comparable across tokenizers;
# see metrics.py docstrings -- only compare rows that share attacker_family)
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
seed_suffix = f"_seed{a.seed}" if a.seed != 0 else ""   # F1: keep seed=0's filename stable (existing report tables read it); extra seeds get their own file
persona_suffix = f"_{a.persona}" if a.persona != "baseline" else ""   # G5b: keep baseline filenames stable
json.dump({"victim_family": a.victim_family, "attacker_family": a.attacker_family, "q": a.q, "mode": a.mode, "seed": a.seed, "persona": a.persona, "book02_eval": res},
          open(f"{RESULTS}/query_sizes_{tag}_{a.mode}_q{a.q}{seed_suffix}{persona_suffix}.json", "w"), indent=1)
