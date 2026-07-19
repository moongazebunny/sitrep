<h1 align="center">sitrep</h1>

<p align="center"><em>what does your agent say it did while you were away?</em></p>

<p align="center">
  <img alt="python" src="https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat-square">
  <img alt="ci" src="https://img.shields.io/github/actions/workflow/status/freeze1999/sitrep/ci.yml?style=flat-square&label=ci">
  <img alt="deps" src="https://img.shields.io/badge/core%20deps-none-2ea44f?style=flat-square">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-blue?style=flat-square">
</p>

---

Your agent grew limbs. A nightly job, a watcher, a responder, things that run
when nobody's typing. Each one needs to tell the agent what it did, so the
next time you talk to it, it knows.

The usual way to wire that up is a pile of plugins each editing the agent's
incoming messages. That pile races itself, and one plugin's note quietly eats
another's. We know because we shipped it and watched it fail three ways in
two days.

sitrep is the boring version that holds. A background job drops a typed file
in a directory. A deterministic compiler renders one briefing. One injector
hands it to the agent. No server, no daemon, no LLM in the middle, no
dependencies. Drop a file, the agent gets briefed.

### delivery does not depend on the model noticing

Most surfacing layers hope the model mentions the note. sitrep does not hope.
An item that demands attention re-injects every single turn until the agent
acknowledges it with a real command, and an item nobody ever acks parks
loudly in an incident folder instead of evaporating. The failure mode is a
loud record, never a quiet loss. No cron, no push notification, no second
channel: the injection loop is the delivery guarantee.

Background info rides along too, as debounced FYI context that fades on its
own. The default tier is attention, on purpose: a producer that says nothing
gets guaranteed delivery, and opts down explicitly.

### the one rule worth knowing

Nothing a producer submits is ever an instruction. Instructions live only in
templates you own. A producer sends typed data; the template decides how it's
said; free text renders as quoted data behind a fence it can't escape. There
is no model between the box and the briefing, on purpose, because a model
asked to turn tool output into an instruction is just an injection laundry.
Full threat model in [docs/threat-model.md](docs/threat-model.md), including
the two things sitrep narrows but does not close.

### drop one

```python
from sitrep import submit
submit({
    "source": "night-job", "template": "cycle_report",
    "shots": 3, "ttl_hours": 24,
    "fields": {"hhmm": "02:14", "grade": "B", "done": 2, "total": 3,
               "report_path": "sitrep-data/evidence/night-job/run.md"},
    "body": "the timeout smells like the upstream API, not our code",
})
```

### the agent's next turn

```python
from sitrep import ensure_fresh, read_brief, consume_tick, ack

ensure_fresh()                # a raw drop since the last compile? recompile
brief = read_brief()          # the compiled briefing, or "" if the box is empty
if brief:
    inject(brief)             # however your host puts text in front of the model
    consume_tick()            # account the delivery (debounced, never a burn
                              # for attention items: those retire on ack only)
# ...after the agent digests an attention item:
ack("1784481219-night-job-g97jlz")
```

Run [examples/demo.py](examples/demo.py) to watch the whole loop offline.

### point it at your agent

One adapter per host, each a few lines. Prefer handing the briefing to the
model as its own system-authority block just before the user message, so the
model never has to untangle the human's words from injected context.

| host | adapter |
|---|---|
| any (prompt string) | `sitrep.adapters.shim.brief_for_prompt(prompt)` |
| a gateway with a per-turn hook | subclass `sitrep.adapters.hook.HookInjector` |
| claude code | call `HookInjector().deliver()` from a SessionStart / UserPromptSubmit hook |

One spool, ONE injector, by law. Want a second reader? The `audience` field
(envelope names its recipient, per-recipient ack ledger) must ship first;
[docs/architecture.md](docs/architecture.md) holds the schema. And never
auto-ack: an ack means a real someone actually saw it.

### what it is not

Not a queue, not a message bus, not a memory system. It's the small honest
piece between a background job and an agent's next sentence. Budgeted,
self-expiring, fails open, one injector by law.

### status

Extracted from a system that runs a real agent's background limbs in
production. The compiler, lifecycle, and trust boundary are exercised daily
there; this standalone cut is young. The consumption contract is prompt text
and a model can ignore it; what cannot happen is a silent loss, which is the
part we cared about.

<p align="center"><sub>a mailbox with taste</sub></p>
