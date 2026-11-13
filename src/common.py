"""Shared paths/constants."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_MODEL = os.path.join(ROOT, "models", "Llama-3.2-1B")
PROC = os.path.join(ROOT, "data", "processed")
ADAPTERS = os.path.join(ROOT, "adapters")
RESULTS = os.path.join(ROOT, "results")
for d in (PROC, ADAPTERS, RESULTS):
    os.makedirs(d, exist_ok=True)
BLOCK = 512
