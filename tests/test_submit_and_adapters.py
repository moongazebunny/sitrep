"""The front door and the delivery shims."""
import time

from sitrep import submit
from sitrep.adapters.hook import HookInjector
from sitrep.adapters.shim import brief_for_prompt


def _env(ev, **kw):
    e = {"source": "test", "template": "cycle_report", "shots": 2,
         "ttl_hours": 24, "ts": time.time(),
         "fields": {"hhmm": "14:00", "grade": "A", "done": 2, "total": 3,
                    "report_path": str(ev)},
         "body": ""}
    e.update(kw)
    return e


def test_submit_validates_before_dropping(box):
    home, ev = box
    ok, msg = submit(_env(ev, source="evil"))
    assert not ok and "rejected" in msg
    assert not list((home / "inbox").glob("*.json"))


def test_submit_signs_for_a_keyed_producer(box):
    home, ev = box
    ok, msg = submit(_env(ev, source="signed"))
    assert ok, msg
    dropped = next((home / "inbox").glob("*-signed-*.json"))
    assert '"sig"' in dropped.read_text()


def test_shim_prepends_briefing_and_accounts(box):
    home, ev = box
    submit(_env(ev, priority="available"))
    out = brief_for_prompt("what did I miss?")
    assert out.startswith("[SITREP") and out.endswith("what did I miss?")
    out2 = brief_for_prompt("anything else?")   # debounce 0: burns again
    assert out2.startswith("[SITREP")


def test_hook_injector_requests_a_system_block(box):
    home, ev = box
    submit(_env(ev))
    got = HookInjector().deliver()
    assert got and got["target"] == "system_block" and "[id: " in got["context"]


def test_hook_injector_silent_on_empty_box(box):
    assert HookInjector().deliver() is None
