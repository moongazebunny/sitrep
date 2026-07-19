# architecture

One box, one compiler, one slot.

```
producers                 the compiler                  the agent
---------                 ------------                  ---------
night job ──┐
watcher   ──┼─> inbox/*.json ──> validate ──> render ──> SITREP.json ──> ONE injector ──> the model's turn
anything  ──┘   (typed,          (registry,   (templates,  (one atomic                    (ephemeral, once
                signed)          HMAC,        budget)      snapshot)                       per turn)
                                 sanitizers)
```

A producer is anything that acts while nobody is typing. It drops a typed
JSON envelope into a spool directory: source, template name, priority, typed
fields, an optional free-text body, a TTL. That is the entire producer API; a
shell script can do it with `mv`.

The compiler is deterministic: no model calls, no network, ever. It validates
each envelope against the operator-owned registry (who may file, which
templates, whose evidence directory), verifies the producer's HMAC when a key
is registered, type-sanitizes every field, realpath-clamps every path to that
producer's own evidence root, renders through the template, sorts by tier,
enforces a hard token budget, and writes one briefing as one atomic snapshot.

The injector is the only per-host piece, and its contract is one sentence:
once per agent turn, `ensure_fresh()`, `read_brief()`, put the text in front
of the model ephemerally, `consume_tick()`. Prefer delivering the briefing as
its own system-authority block just before the user message: the model should
never have to untangle the human's words from injected context, and
everything upstream stays byte-identical for prompt caching.

## the three tiers

| tier | renders as | retires by |
|---|---|---|
| `surface` (default) | numbered attention item with an `[id]` | explicit `ack(id)` only |
| `available` | background context line | debounced shots, then TTL |
| `pinned` | standing banner | TTL or producer update |

The default is the attention tier on purpose: a producer that says nothing
gets guaranteed delivery, and opts DOWN to background explicitly.

## delivery is absolute

Most surfacing layers hope the model mentions the note. This one does not
hope. An attention item re-injects every single turn until the agent
acknowledges it with a real command. It cannot be exhausted by chatter (it
burns no shots), it cannot be evicted by the budget quietly (extras past the
render cap stay live and rotate in), and it cannot evaporate:

- unacked past its deadline: a state flag and an escalation record;
- delivered `max_surface_deliveries` debounced counts without an ack
  (a stuck item, not an urgent one): parked in `escalated/`, loudly;
- expired unacked: parked in `escalated/`, loudly;
- flooded: attention overflow parks in `escalated/`, never silently consumed.

The failure mode is a loud incident record, never a quiet loss. Escalation
notifications are a debug tool (`escalation_mode: notify` queues events to an
outbox; an explicit `notify` command hands them to your transport). If the
delivery loop needs a cron babysitter, the loop is broken; fix the loop.

## the ack

`ack(id)` is the only early exit the attention tier has, and it is the
evidence that a real someone actually saw the item. Exact id only. Never
automate it from the delivery path: an auto-ack is a silent loss with
paperwork. The briefing itself never contains the ack command line, only the
id; the command belongs in the agent's operator notes, not its working memory.

## one injector, and the gate for a second

The whole design assumes exactly one injector per spool. Two injectors mean
an item's delivery accounting is shared between readers with different duties,
and an agent that cannot ack inherits items it can never retire. Before a
second injector is ever wired, the `audience` field must ship: the envelope
names its recipient, injectors register an identity, only matching items
inject, and the ack ledger is keyed per recipient. Until then: one spool, one
injector, by law.

## lifecycle state

Runtime accounting lives under the envelope's `_state` key (excluded from the
producer's signature): `shots_left`, `last_injected_at`, `last_burn_at`,
`delivered_count`, `last_counted_at`, `escalation_sent_at`, `acked_at`, and
the terminal stamps. Writes are atomic (tmp + rename) and serialized by an
advisory lock that fails open: a contended lock logs and proceeds, because
nothing on the context path may ever block a turn.
