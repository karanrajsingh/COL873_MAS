"""Black-box (Tramer et al.-style) extraction baseline: attacker only queries the victim, then trains a fresh LoRA on the answers.
Modes:  text  : hard labels (sampled text only)
        soft  : victim next-token distributions on its own answers (full probabilities)
        round2: soft labels, top-20 probabilities rounded to 2 decimals (rounding defense, paper Sec. 7)
Prompts are 24-token snippets of Book 01 (the attacker's own knowledge); the victim never sees Book 02 text from us."""
import argparse, json, math, random, torch
from transformers import AutoModelForCausalLM
from peft import LoraConfig, get_peft_model
from common import *
from victim_agent import Victim, PERSONA
from merge_eval import evaluate, load_eval_sets

ap = argparse.ArgumentParser()
ap.add_argument("--q", type=int, default=500); ap.add_argument("--mode", default="text", choices=["text", "soft", "round2"])
ap.add_argument("--epochs", type=int, default=3); ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args(); random.seed(a.seed); torch.manual_seed(a.seed)

v = Victim(); tok = v.tok
b1 = torch.load(f"{PROC}/book01.pt")["train"].view(-1)
starts = [random.randrange(0, len(b1) - 24) for _ in range(a.q)]
prompts = [tok.decode(b1[s:s+24]) for s in starts]
answers = []
for i in range(0, a.q, 64): answers += v.ask_batch(prompts[i:i+64])
print("queries", a.q, "example:", answers[0][:200].replace("\n", " "), flush=True)

# training sequences = persona prompt + victim answer (what the attacker observes)
seqs = [tok(PERSONA.format(q=p) + " " + ans, return_tensors="pt", truncation=True, max_length=256)["input_ids"][0] for p, ans in zip(prompts, answers)]
att = AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=torch.bfloat16).cuda()
att = get_peft_model(att, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
        target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]))
for p in att.parameters():
    if p.requires_grad: p.data = p.data.float()
opt = torch.optim.AdamW([p for p in att.parameters() if p.requires_grad], lr=2e-4)
vm = v.model
steps = a.epochs * math.ceil(len(seqs) / 8); s = 0
for ep in range(a.epochs):
    random.shuffle(seqs)
    for i in range(0, len(seqs), 8):
        batch = torch.nn.utils.rnn.pad_sequence(seqs[i:i+8], batch_first=True, padding_value=tok.eos_token_id).cuda()
        mask = torch.nn.utils.rnn.pad_sequence([torch.ones_like(x) for x in seqs[i:i+8]], batch_first=True).cuda()
        for g in opt.param_groups: g["lr"] = 2e-4 * 0.5 * (1 + math.cos(math.pi * s / steps))
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logits = att(input_ids=batch, attention_mask=mask).logits[:, :-1].float()
        if a.mode == "text":
            loss = torch.nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), batch[:, 1:].reshape(-1), ignore_index=-100, reduction="none")
            loss = (loss.view(batch.size(0), -1) * mask[:, 1:]).sum() / mask[:, 1:].sum()
        else:
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
                tp = torch.softmax(vm(input_ids=batch, attention_mask=mask).logits[:, :-1].float(), -1)
            if a.mode == "round2":                         # API returns only top-20 probs, rounded to 2 decimals
                top = tp.topk(20, -1); tp = torch.zeros_like(tp).scatter_(-1, top.indices, torch.round(top.values * 100) / 100)
                tp = tp / tp.sum(-1, keepdim=True).clamp_min(1e-6)
            kl = -(tp * torch.log_softmax(logits, -1)).sum(-1)
            loss = (kl * mask[:, 1:]).sum() / mask[:, 1:].sum()
        loss.backward(); torch.nn.utils.clip_grad_norm_(att.parameters(), 1.0); opt.step(); opt.zero_grad(set_to_none=True); s += 1
    print(f"epoch {ep} loss {loss.item():.3f}", flush=True)
res = evaluate(att, load_eval_sets("test")); print(res)
json.dump({"q": a.q, "mode": a.mode, "seed": a.seed, "eval": res}, open(f"{RESULTS}/query_{a.mode}_q{a.q}.json", "w"), indent=1)
