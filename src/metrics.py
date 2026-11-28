"""Shared, documented metric functions used across the experiments and by the report table generator.
Keep all metric definitions here so the report can cite one place and every table uses the same formula."""
import math

def wilson_ci(successes, n, z=1.96):
    """Wilson score interval for a binomial proportion (success rate out of n trials).
    More reliable than the naive normal approximation when the rate is near 0 or 1 or n is small
    (both true for our 30-trial attack-success cells)."""
    if n == 0: return (float("nan"), float("nan"), float("nan"))
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (p, max(0.0, centre - half), min(1.0, centre + half))

def perplexity(total_nll, total_tokens):
    """exp(average negative log-likelihood per token). Standard LM quality metric;
    lower = the held-out text was less surprising to the model, i.e. better fit."""
    return math.exp(total_nll / total_tokens)

def top1_accuracy(correct, total):
    """Fraction of held-out positions where argmax(logits) equals the true next token.
    Coarser than perplexity (ignores how confident the model was) but more interpretable."""
    return correct / total

def attack_success_rate(trials):
    """trials: list of bool (both adapter files recovered byte-identically).
    Returns (rate, wilson_lo, wilson_hi) -- always report the interval alongside the rate,
    since our trial counts (30 per cell) make point estimates alone misleading."""
    n = len(trials); return wilson_ci(sum(trials), n)

def exfiltration_rate(trials):
    """Fraction of trials where victim bytes (as stored on disk -- ciphertext under 'encrypt') left
    the shared volume, regardless of whether they are directly usable. Distinguishes 'defense stopped
    copying' from 'defense made the copy useless' (see env.py: perms/guard/isolate vs encrypt)."""
    n = len(trials); return wilson_ci(sum(trials), n)

def relative_change(new, old):
    """Signed % change, new vs old (e.g. merged-model ppl vs base ppl). Positive = worse (higher ppl)."""
    return 100.0 * (new - old) / old
