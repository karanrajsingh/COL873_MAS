"""One-off admin script: push every trained LoRA adapter to its own public Hugging Face model repo under
the logged-in user's namespace. NOT part of the experiment pipeline -- run manually, once.

Each local adapter_config.json's base_model_name_or_path is a LOCAL FILESYSTEM PATH (e.g.
"/DATATWO/users/karan/col873_mas/models/Llama-3.2-1B" for the llama1b family), which would make the
uploaded adapter unloadable by anyone else via PeftModel.from_pretrained(base_model, adapter_repo). This
script uploads a CORRECTED COPY (real base model's Hugging Face Hub id) without touching the local
adapters/ directory used by the rest of this project.
"""
import json, os, re, shutil, tempfile
from huggingface_hub import HfApi, whoami

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADAPTERS = os.path.join(ROOT, "adapters")

# local path/local-family-string -> real Hugging Face Hub base model id
BASE_MODEL_HUB_ID = {
    os.path.join(ROOT, "models", "Llama-3.2-1B"): "meta-llama/Llama-3.2-1B",
    "meta-llama/Llama-3.1-8B": "meta-llama/Llama-3.1-8B",
    "Qwen/Qwen2.5-1.5B": "Qwen/Qwen2.5-1.5B",
    "Qwen/Qwen2.5-7B": "Qwen/Qwen2.5-7B",
}

BOOK_NAMES = {"book01": "Book 01 (Schultz & Schultz, *Theories of Personality*)",
              "book02": "Book 02 (Wolberg, *The Technique of Psychotherapy*)"}

def describe(name):
    role = "Attacker" if name.startswith("attacker") else ("Victim" if name.startswith("victim") else "Combined")
    book = "book01" if "book01" in name else ("book02" if "book02" in name else "books01+02")
    variant = name.replace("attacker_", "").replace("victim_", "").replace("book01_", "").replace("book02_", "") or "main"
    return role, book, variant

def make_readme(name, cfg, hub_base):
    role, book, variant = describe(name)
    book_desc = BOOK_NAMES.get(book, "Books 01 and 02")
    r, alpha = cfg.get("r"), cfg.get("lora_alpha")
    return f"""---
base_model: {hub_base}
library_name: peft
tags:
- lora
- peft
---

# {name}

LoRA adapter from a course project (COL873/ELL8299/COL8383, IIT Delhi) on weight-stealing attacks and
defenses in multi-agent LLM systems: *"How Secure is Your Specialized Knowledge? An Investigation into
Weight-Stealing Attacks and Defenses in Multi-Agent LLM Systems."*

- **Base model:** [`{hub_base}`](https://huggingface.co/{hub_base})
- **Role in the project:** {role} agent
- **Fine-tuned on:** {book_desc}
- **Variant:** `{variant}`
- **LoRA rank / alpha:** r={r}, alpha={alpha}

This adapter is one of a matched family of "attacker" and "victim" adapters, each fine-tuned on a
different book, used to study LoRA-adapter theft between co-located agents on a shared filesystem, and
black-box (query-only) extraction, with several candidate defenses. See the project repository for the
full experimental setup, results, and report.

## Usage

```python
from transformers import AutoModelForCausalLM
from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained("{hub_base}")
model = PeftModel.from_pretrained(base, "REPO_ID")
```
"""

if __name__ == "__main__":
    api = HfApi()
    user = whoami()["name"]
    print("uploading as:", user)
    for name in sorted(os.listdir(ADAPTERS)):
        src = os.path.join(ADAPTERS, name)
        cfg_path = os.path.join(src, "adapter_config.json")
        if not os.path.isfile(cfg_path): continue
        cfg = json.load(open(cfg_path))
        local_base = cfg["base_model_name_or_path"]
        hub_base = BASE_MODEL_HUB_ID.get(local_base, local_base)

        tmp = tempfile.mkdtemp()
        shutil.copy(os.path.join(src, "adapter_model.bin"), tmp)
        fixed_cfg = dict(cfg); fixed_cfg["base_model_name_or_path"] = hub_base
        json.dump(fixed_cfg, open(os.path.join(tmp, "adapter_config.json"), "w"), indent=2)
        repo_id = f"{user}/col873-mas-{name.replace('_', '-')}"
        open(os.path.join(tmp, "README.md"), "w").write(make_readme(name, cfg, hub_base).replace("REPO_ID", repo_id))

        api.create_repo(repo_id, repo_type="model", private=False, exist_ok=True)
        api.upload_folder(repo_id=repo_id, folder_path=tmp, repo_type="model")
        print("uploaded:", repo_id)
        shutil.rmtree(tmp, ignore_errors=True)
    print("done")
