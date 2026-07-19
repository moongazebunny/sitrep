"""Hook adapter base: for hosts with a per-turn pre-model hook.

Subclass, or just call deliver() from your host's hook, and hand the returned
dict to whatever your host does with injected context. The `system_block`
flag says how the text SHOULD ride: as a separate system-authority message
inserted just before the current user message, never appended into the
human's own text. Hosts that cannot do that may still append, but the model
then has to untangle who said what; prefer the block.

Delivery is ephemeral by contract: the briefing goes into the API call only,
never into the persisted transcript, or the agent's own history harvesting
will echo it back as a fake memory.
"""
from __future__ import annotations

from ..compile import consume_tick, ensure_fresh, read_brief


class HookInjector:
    """Once per external turn: fresh -> read -> account -> hand over."""

    system_block = True

    def deliver(self):
        """Returns {"context": text, "target": "system_block"} or None."""
        try:
            ensure_fresh()
            brief = read_brief()
            if not brief:
                return None
            consume_tick()
            out = {"context": brief}
            if self.system_block:
                out["target"] = "system_block"
            return out
        except Exception:
            return None  # fail-open: a broken mailbox never blocks a turn
