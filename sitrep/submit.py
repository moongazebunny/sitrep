"""Validate-before-drop: a producer hears about a bad envelope at submit time
instead of finding it in rejected/ later. If the producer has a key in the
registry, the envelope is signed here, so every producer using this helper
gets authenticity for free. Direct writes into inbox/ (tmp + os.replace) are
also legal; ensure_fresh() makes them surface on the next turn regardless."""
from __future__ import annotations

import json
import os
import random
import string
import time

from . import compile as C
from .schema import validate_envelope
from .sign import producer_secret, sign_envelope, verify_sig


def submit(env):
    """(ok, message). Validates, signs when possible, drops atomically,
    recompiles so the next turn sees the new briefing."""
    producers = C.load_producers()
    try:
        prod = producers.get(str(env.get("source", ""))) or {}
        secret = producer_secret(prod)
        if secret and secret != "__UNREADABLE__" and not env.get("sig"):
            env["sig"] = sign_envelope(env, secret)
    except Exception:
        pass  # an unsigned envelope is rejected below with a clear error
    clean, err = validate_envelope(env, producers, C.load_templates(), verify_sig)
    if clean is None:
        return False, f"rejected: {err}"
    inbox = C.home() / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    name = f"{int(time.time())}-{clean['source']}-{rand}.json"
    tmp = inbox / (name + ".tmp")
    tmp.write_text(json.dumps(env, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, inbox / name)
    rep = C.compile_sitrep()
    return True, f"dropped {name}; compiled: {rep}"
