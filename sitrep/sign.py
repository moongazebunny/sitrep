"""Per-producer envelope authenticity (HMAC-SHA256).

An envelope self-declares its `source`; with a key registered for that
producer, the claim must be PROVEN. The signature covers a canonical form of
everything except `sig` itself and `_state` (the runtime mutates `_state`
after filing; the producer's signature must survive lifecycle ticks).

Opt-in per producer: a producer with no key configured is accepted unchecked,
so the mechanism degrades gracefully on hosts that do not need it. An
unreadable keyfile fails CLOSED: a producer that claims a key but cannot
prove it gets quarantined, not waved through.
"""
from __future__ import annotations

import hashlib
import hmac as _hmac
import json


def canonical(env) -> bytes:
    core = {k: v for k, v in env.items() if k not in ("sig", "_state")}
    return json.dumps(core, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def sign_envelope(env, secret) -> str:
    key = secret.encode("utf-8") if isinstance(secret, str) else secret
    return _hmac.new(key, canonical(env), hashlib.sha256).hexdigest()


def producer_secret(prod):
    """Inline `secret:` or `secret_file:` (a 0600 keyfile) in the registry.
    None = no key configured (check disabled). "__UNREADABLE__" = the
    registry names a keyfile that cannot be read; verification fails closed."""
    s = prod.get("secret")
    if s:
        return str(s)
    kf = prod.get("secret_file")
    if kf:
        try:
            return open(kf).read().strip()
        except OSError:
            return "__UNREADABLE__"
    return None


def verify_sig(env, prod):
    """(ok, error). The check injected into schema.validate_envelope."""
    secret = producer_secret(prod)
    if secret is None:
        return True, ""            # keyless producer: opt-in unchecked
    if secret == "__UNREADABLE__":
        return False, "producer keyfile unreadable (failing closed)"
    sig = str(env.get("sig", ""))
    if not sig:
        return False, "missing signature (producer has a key registered)"
    if not _hmac.compare_digest(sig, sign_envelope(env, secret)):
        return False, "bad signature"
    return True, ""
