"""The zero-dependency adapter: prepend the briefing to a prompt string.

For hosts with no hook system at all: call brief_for_prompt() with the prompt
you were about to send, and it returns the prompt with the briefing attached
(and the delivery accounted). The briefing text goes ABOVE the prompt so the
model reads its working memory before the human's words.
"""
from __future__ import annotations

from ..compile import consume_tick, ensure_fresh, read_brief


def brief_for_prompt(prompt: str) -> str:
    ensure_fresh()
    brief = read_brief()
    if not brief:
        return prompt
    consume_tick()
    return f"{brief}\n\n{prompt}"
