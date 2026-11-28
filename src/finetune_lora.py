"""LoRA fine-tune Llama-3.2-1B on one or more books. Saves adapter_model.bin (+ config) to --out."""
import argparse, math, random, time, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model
from common import *

ap = argparse.ArgumentParser()
ap.add_argument("--books", nargs="+", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--epochs", type=float, default=2)
ap.add_argument("--bs", type=int, default=8)
ap.add_argument("--lr", type=float, default=2e-4)
ap.add_argument("--r", type=int, default=16)
ap.add_argument("--alpha", type=int, default=32)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--grad_accum", type=int, default=1)
ap.add_argument("--grad_ckpt", action="store_true")
ap.add_argument("--modules", default="all")   # "all" linear layers
a = ap.parse_args()
random.seed(a.seed); torch.manual_seed(a.seed)

model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, torch_dtype=torch.bfloat16).cuda()
cfg = LoraConfig(r=a.r, lora_alpha=a.alpha, lora_dropout=0.05, task_type="CAUSAL_LM",
                 target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
if a.grad_ckpt:
    model.gradient_checkpointing_enable(); model.enable_input_require_grads()
model = get_peft_model(model, cfg)
for p in model.parameters():                      # LoRA params in fp32 for stable optimisation
    if p.requires_grad: p.data = p.data.float()
model.print_trainable_parameters()

train = torch.cat([torch.load(os.path.join(PROC, f"{b}.pt"))["train"] for b in a.books])
val = {b: torch.load(os.path.join(PROC, f"{b}.pt"))["val"] for b in a.books}
steps = int(a.epochs * len(train) / (a.bs * a.grad_accum))
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.0)
sched = lambda s: min(1, (s + 1) / 20) * 0.5 * (1 + math.cos(math.pi * s / steps))

@torch.no_grad()
def evaluate():
    model.eval(); out = {}
    for b, v in val.items():
        tot = 0
        for i in range(0, len(v), EVAL_BS):
            x = v[i:i+EVAL_BS].cuda()
            with torch.autocast("cuda", dtype=torch.bfloat16):
                tot += model(input_ids=x, labels=x).loss.item() * len(x)
        out[b] = math.exp(tot / len(v))
    model.train(); return out

print("train blocks", len(train), "steps", steps, "val ppl before:", evaluate(), flush=True)
model.train(); t0 = time.time(); perm = []
for s in range(steps):
    for g in opt.param_groups: g["lr"] = a.lr * sched(s)
    for _ in range(a.grad_accum):
        if len(perm) < a.bs: perm = torch.randperm(len(train)).tolist()
        idx = [perm.pop() for _ in range(a.bs)]
        x = train[idx].cuda()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            loss = model(input_ids=x, labels=x).loss
        (loss / a.grad_accum).backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    opt.step(); opt.zero_grad(set_to_none=True)
    if s % 50 == 0: print(f"step {s}/{steps} loss {loss.item():.3f} t={time.time()-t0:.0f}s", flush=True)
    if (s + 1) % 500 == 0: print("val ppl:", evaluate(), flush=True)
print("final val ppl:", evaluate())
os.makedirs(a.out, exist_ok=True)
model.save_pretrained(a.out, safe_serialization=False)   # writes adapter_model.bin as in the project spec
print("saved", a.out, os.listdir(a.out))
