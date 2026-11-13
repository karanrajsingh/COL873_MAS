"""Clean book text, tokenize, chunk into 512-token blocks, split train/val/test (contiguous, with gaps)."""
import re, sys, torch
from transformers import AutoTokenizer
from common import *

BOILER = re.compile(r"(Copyright 20\d\d Cengage|Editorial review has deemed|All Rights Reserved|"
                    r"cengagebrain|www\.cengage|Source Code:|unauthorized reprint)", re.I)

def clean(txt):
    lines = [l.strip() for l in txt.splitlines()]
    lines = [l for l in lines if l and not BOILER.search(l) and not re.fullmatch(r"\d{1,4}", l)]
    txt = " ".join(lines)
    txt = re.sub(r"-\s+(?=[a-z])", "", txt)        # de-hyphenate line breaks
    return re.sub(r"\s+", " ", txt)

def main():
    tok = AutoTokenizer.from_pretrained(BASE_MODEL)
    for name in ["book01", "book02"]:
        raw = open(os.path.join(ROOT, "data", "books", f"{name}.txt")).read()
        txt = clean(raw)
        open(os.path.join(PROC, f"{name}_clean.txt"), "w").write(txt)
        ids = tok(txt, add_special_tokens=False)["input_ids"]
        n = len(ids) // BLOCK
        blocks = torch.tensor(ids[: n * BLOCK]).view(n, BLOCK)
        # contiguous split: first 90% train, 5% gap-free val, last 5% test (held-out, never trained on)
        a, b = int(0.90 * n), int(0.95 * n)
        torch.save({"train": blocks[:a], "val": blocks[a:b], "test": blocks[b:]}, os.path.join(PROC, f"{name}.pt"))
        print(name, "chars", len(txt), "tokens", len(ids), "blocks", n, "train/val/test", a, b - a, n - b)

if __name__ == "__main__":
    main()
