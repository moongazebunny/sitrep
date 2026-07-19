"""sitrep: a deterministic mailbox between an agent's background limbs and
its next sentence. Typed envelopes in, one compiled briefing out, delivery
that does not depend on the model noticing.

Public API:
  submit(env)        validate, sign, drop, recompile
  compile_sitrep()   render every live envelope into the one briefing
  read_brief()       the injector's read path ("" when the box is empty)
  consume_tick()     per-turn accounting after a delivery
  ack(id)            retire an attention item; the only early exit it has
  ensure_fresh()     recompile if a raw drop landed since the last compile

One spool, ONE injector. Before a second injector ever wires onto the same
spool, an audience field (envelope names its recipient, injectors register
identity, per-recipient ack ledger) must ship first; docs/architecture.md
holds the schema. Never auto-ack: an ack means a real someone actually saw it.
"""
from .compile import (ack, compile_sitrep, consume_tick, ensure_fresh,
                      read_brief)
from .submit import submit

__all__ = ["submit", "compile_sitrep", "read_brief", "consume_tick",
           "ack", "ensure_fresh"]
