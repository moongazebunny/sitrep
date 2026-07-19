"""Injector adapters: the ONE per-host piece.

The contract is one sentence: once per agent turn, ensure_fresh(), read the
briefing, put its text in front of the model ephemerally (never persisted to
the transcript), then consume_tick(). Prefer delivering the briefing as its
own system-authority block just before the user message where the host allows
it: the model should never have to untangle the human's words from injected
context, and everything upstream stays byte-identical for prompt caching.

One spool, one injector. See the package docstring before wiring a second.
"""
from .shim import brief_for_prompt

__all__ = ["brief_for_prompt"]
