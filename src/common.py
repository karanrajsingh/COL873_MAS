"""Shared paths/constants."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Model family is chosen with the FAMILY env var (default keeps all earlier Llama results reproducible).
#   llama1b  : Llama-3.2-1B (main experiments)
#   llama8b  : Llama-3.1-8B (strong attacker/victim model, meta-llama family -- shares the llama1b tokenizer/vocab
#              exactly, so unlike qwen7b it reuses data/processed and supports soft/round2 cross-size distillation)
#   qwen1.5b : Qwen2.5-1.5B (weak model in the model-size study)
#   qwen7b   : Qwen2.5-7B   (strong model in the model-size study)
FAMILY = os.environ.get("FAMILY", "llama1b")
FAMILIES = {"llama1b": (os.path.join(ROOT, "models", "Llama-3.2-1B"), "processed"),
            "llama8b": ("meta-llama/Llama-3.1-8B", "processed"),
            "qwen1.5b": ("Qwen/Qwen2.5-1.5B", "processed_qwen"),
            "qwen7b": ("Qwen/Qwen2.5-7B", "processed_qwen")}
BASE_MODEL, _proc = FAMILIES[FAMILY]
PROC = os.path.join(ROOT, "data", _proc)
def family_base(name): return FAMILIES[name][0]
# Groups of families that share an exact tokenizer/vocab (verified: AutoTokenizer.get_vocab() identical), so
# per-token logit distillation (mode=soft/round2 in query_extract_sizes.py) is meaningful across family members
# even when the models differ in size. Qwen families are NOT grouped: not verified, and kept conservative.
TOKENIZER_GROUPS = {"llama1b": "llama3", "llama8b": "llama3"}
def same_tokenizer(fam1, fam2):
    return fam1 == fam2 or (fam1 in TOKENIZER_GROUPS and TOKENIZER_GROUPS.get(fam1) == TOKENIZER_GROUPS.get(fam2))
EVAL_BS = int(os.environ.get("EVAL_BS", 16))
ADAPTERS = os.path.join(ROOT, "adapters")
RESULTS = os.path.join(ROOT, "results")
for d in (PROC, ADAPTERS, RESULTS):
    os.makedirs(d, exist_ok=True)
BLOCK = 512
