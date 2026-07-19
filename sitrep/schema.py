"""Envelope and template validation: the trust boundary of the whole system.

Everything a producer submits is data, never instruction. Fields are typed and
sanitized, paths are realpath-clamped to that producer's own evidence root,
timestamps must be finite and must not come from the future, and the spool
filename itself (which later becomes a model-visible id) must be inert ascii.
A single failed check quarantines the envelope; nothing partial ever renders.
"""
from __future__ import annotations

import math
import os
import re
import time
from pathlib import Path

PRIORITIES = ("pinned", "surface", "available")

# The filename becomes the model-visible ack id, so it must be inert:
# plain ascii, no spaces, quotes, shell metacharacters, or control bytes.
SAFE_NAME = re.compile(r"[A-Za-z0-9._-]{1,80}\.json")


# ---------- field sanitizers ----------
def _san_hhmm(v, _root):
    v = re.sub(r"[^\d:]", "", str(v))[:5]
    return v or "??:??"


def _san_grade(v, _root):
    v = re.sub(r"[^A-FN]", "", str(v).upper())[:1]
    return v or "?"


def _san_int(v, _root):
    try:
        return str(int(v))
    except Exception:
        return "?"


def _san_str(v, _root):
    v = re.sub(r"[\x00-\x1f\x7f]", " ", str(v))
    return v[:200]


def _san_path(v, root):
    """Realpath-clamp to the producer's evidence_root; outside -> refused."""
    try:
        rp = Path(os.path.expanduser(str(v))).resolve()
        rr = Path(os.path.expanduser(str(root))).resolve()
        if rp == rr or str(rp).startswith(str(rr) + os.sep):
            return str(rp)
    except OSError:
        pass
    return None  # caller rejects the envelope


SANITIZERS = {"hhmm": _san_hhmm, "grade": _san_grade, "int": _san_int,
              "str": _san_str, "path": _san_path}


def sanitize_body(v, max_chars):
    """Free text renders as QUOTED DATA behind a fence it cannot escape."""
    v = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", str(v))
    v = v.replace("```", "'''")
    if len(v) > max_chars:
        v = v[:max_chars] + " ...(truncated)"
    return v


def validate_envelope(env, producers, templates, verify_sig):
    """(clean_env | None, error). Pure given its inputs; `verify_sig` is the
    authenticity check (see sign.py), injected so this module stays pure."""
    if not isinstance(env, dict):
        return None, "not a dict"
    src = str(env.get("source", ""))
    prod = producers.get(src)
    if not prod:
        return None, f"unregistered source: {src!r}"
    ok, err = verify_sig(env, prod)  # authenticity before anything else
    if not ok:
        return None, f"authenticity: {err}"
    tname = str(env.get("template", ""))
    if tname not in (prod.get("templates") or []):
        return None, f"template {tname!r} not allowed for source {src!r}"
    tpl = templates.get(tname)
    if not tpl:
        return None, f"template {tname!r} does not exist"
    # the absolute tier is the default: a producer that says nothing gets
    # guaranteed delivery, and opts DOWN to fyi/pinned explicitly
    prio = str(env.get("priority", "surface"))
    if prio not in PRIORITIES:
        return None, f"bad priority {prio!r}"
    if not isinstance(env.get("fields", {}), dict):
        return None, "fields must be a dict"
    try:
        shots = max(1, min(10, int(env.get("shots", 2))))
        ttl_h = max(1, min(24 * 14, int(env.get("ttl_hours", 24))))
        ts = float(env.get("ts", time.time()))
        # finite, and never from the future: a future ts defers expiry and
        # the ack deadline forever. 300s clock-skew allowance.
        if not math.isfinite(ts) or ts > time.time() + 300:
            return None, "bad ts (non-finite or future)"
        ack_h = float(env.get("ack_deadline_hours", 0)) or 0.0
        if not math.isfinite(ack_h):
            return None, "bad ack_deadline_hours"
        ack_h = max(0.1, min(168.0, ack_h)) if ack_h else 0.0
    except (TypeError, ValueError):
        return None, "bad shots/ttl/ts"
    root = prod.get("evidence_root", "")
    fields = {}
    for fname, ftype in (tpl["fields"] or {}).items():
        fn = SANITIZERS.get(str(ftype))
        if fn is None:
            return None, f"template declares unknown type {ftype!r}"
        got = fn((env.get("fields") or {}).get(fname, ""), root)
        if got is None:
            return None, f"field {fname!r} failed {ftype} sanitization"
        fields[fname] = got
    return {"source": src, "template": tname, "priority": prio, "shots": shots,
            "ttl_hours": ttl_h, "ts": ts, "ack_deadline_hours": ack_h,
            "fields": fields, "body": str(env.get("body") or "")}, ""
