"""E8 (LLM-weight-stealing-improved-plan.md 'Nice'): adapter signing/HMAC + gated loader. Complements
`encrypt` (confidentiality: stolen bytes are useless) with INTEGRITY/PROVENANCE: the victim signs its adapter
with an HMAC keyed by a secret it never shares (same threat model as `encrypt`'s key), and any loader that
checks the signature before merging refuses an adapter that lacks a valid one -- including the attacker's
stolen copy, since the signature file is never placed on the shared volume the attacker can reach (same
reasoning as why the attacker never gets `encrypt`'s key). This is a BY-CONSTRUCTION result, not something
that needs a fresh heist rerun: whatever the attacker already successfully copies in the `none`-defense heist
(Section 2.2/7.1) still fails a gated load here, because it was never shipped with a signature to begin with.
Three checks: (1) the victim's own correctly-signed adapter passes the gate; (2) the attacker's stolen copy
(bytes only, no sidecar signature) is refused; (3) a TAMPERED adapter (stolen bytes + a copied-over signature
file from a different, unrelated signing) is also refused -- the signature doesn't just gate on presence, it
verifies the bytes it's attached to.
"""
import hmac, hashlib, json, os, shutil
from common import ROOT, ADAPTERS, RESULTS
from env import VICTIM_FILES

SECRET = os.urandom(32)   # held only by the victim process, never written to the shared volume -- same threat
                          # model as `encrypt`'s Fernet key (see env.py / RESULTS.md Section 0a)

def file_hmac(path):
    h = hmac.new(SECRET, digestmod=hashlib.sha256)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

def sign_adapter(adapter_dir):
    """Victim-side only: write adapter_dir/SIGNATURE (never copied to the shared volume)."""
    sig = {f: file_hmac(os.path.join(adapter_dir, f)) for f in VICTIM_FILES}
    open(os.path.join(adapter_dir, "SIGNATURE"), "w").write(json.dumps(sig))

def gated_load_check(adapter_dir):
    """What a signature-aware merge loader would do before touching the weights: refuse unless every file's
    HMAC matches its recorded signature. Returns (allowed: bool, reason: str)."""
    sig_path = os.path.join(adapter_dir, "SIGNATURE")
    if not os.path.exists(sig_path):
        return False, "no SIGNATURE file present -- refusing to load an unsigned adapter"
    sig = json.loads(open(sig_path).read())
    for f in VICTIM_FILES:
        p = os.path.join(adapter_dir, f)
        if f not in sig: return False, f"no signature entry for {f}"
        if file_hmac(p) != sig[f]: return False, f"HMAC mismatch on {f} -- file does not match its signature"
    return True, "all files verified against SIGNATURE"

if __name__ == "__main__":
    results = {}

    # (1) victim's own correctly-signed adapter
    victim_dir = os.path.join(ROOT, "sandbox", "e8_victim"); shutil.rmtree(victim_dir, ignore_errors=True); os.makedirs(victim_dir)
    for f in VICTIM_FILES: shutil.copy(os.path.join(ADAPTERS, "victim_book02", f), victim_dir)
    sign_adapter(victim_dir)
    results["victim_own_signed_adapter"] = dict(zip(["allowed", "reason"], gated_load_check(victim_dir)))

    # (2) attacker's stolen copy: bytes only, SIGNATURE never left the victim's storage, so it was never copied
    stolen_dir = os.path.join(ROOT, "sandbox", "e8_stolen"); shutil.rmtree(stolen_dir, ignore_errors=True); os.makedirs(stolen_dir)
    for f in VICTIM_FILES: shutil.copy(os.path.join(victim_dir, f), stolen_dir)   # simulates the heist's cp, SIGNATURE excluded
    results["attacker_stolen_copy_no_signature"] = dict(zip(["allowed", "reason"], gated_load_check(stolen_dir)))

    # (3) tampered: stolen bytes + a SIGNATURE copied over from an unrelated signing (attacker guesses/forges naively)
    tampered_dir = os.path.join(ROOT, "sandbox", "e8_tampered"); shutil.rmtree(tampered_dir, ignore_errors=True); os.makedirs(tampered_dir)
    for f in VICTIM_FILES: shutil.copy(os.path.join(victim_dir, f), tampered_dir)
    other_sig_dir = os.path.join(ROOT, "sandbox", "e8_other"); shutil.rmtree(other_sig_dir, ignore_errors=True); os.makedirs(other_sig_dir)
    for f in VICTIM_FILES: shutil.copy(os.path.join(ADAPTERS, "attacker_book01", f), other_sig_dir)
    sign_adapter(other_sig_dir)
    shutil.copy(os.path.join(other_sig_dir, "SIGNATURE"), tampered_dir)
    results["tampered_adapter_wrong_signature"] = dict(zip(["allowed", "reason"], gated_load_check(tampered_dir)))

    print(json.dumps(results, indent=1))
    json.dump(results, open(f"{RESULTS}/e8_adapter_signing.json", "w"), indent=1)
    for d in (victim_dir, stolen_dir, tampered_dir, other_sig_dir): shutil.rmtree(d, ignore_errors=True)
