"""The trust boundary: sanitizers, path clamps, timestamps, HMAC."""
import time

from sitrep.compile import load_producers, load_templates
from sitrep.schema import validate_envelope
from sitrep.sign import sign_envelope, verify_sig


def _env(ev, **kw):
    e = {"source": "test", "template": "cycle_report", "shots": 2,
         "ttl_hours": 24, "ts": time.time(),
         "fields": {"hhmm": "14:00", "grade": "A", "done": 2, "total": 3,
                    "report_path": str(ev)},
         "body": ""}
    e.update(kw)
    return e


def _validate(env):
    return validate_envelope(env, load_producers(), load_templates(), verify_sig)


def test_valid_envelope_passes_and_defaults_to_attention(box):
    _, ev = box
    clean, err = _validate(_env(ev))
    assert clean is not None, err
    assert clean["priority"] == "surface"   # absolute tier is the default


def test_unregistered_source_refused(box):
    _, ev = box
    clean, err = _validate(_env(ev, source="evil"))
    assert clean is None and "unregistered" in err


def test_path_outside_evidence_root_refused(box):
    _, ev = box
    clean, err = _validate(_env(ev, fields={
        "hhmm": "1", "grade": "A", "done": 1, "total": 1,
        "report_path": "/etc/passwd"}))
    assert clean is None and "report_path" in err


def test_future_and_nonfinite_ts_refused(box):
    _, ev = box
    assert _validate(_env(ev, ts=time.time() + 9000))[0] is None
    assert _validate(_env(ev, ts=float("nan")))[0] is None


def test_fields_must_be_a_dict(box):
    _, ev = box
    clean, err = _validate(_env(ev, fields=[1, 2]))
    assert clean is None and "dict" in err


def test_keyed_producer_requires_a_valid_signature(box):
    _, ev = box
    unsigned = _env(ev, source="signed")
    clean, err = _validate(unsigned)
    assert clean is None and "missing signature" in err

    good = _env(ev, source="signed")
    good["sig"] = sign_envelope(good, "test-secret-key")
    assert _validate(good)[0] is not None

    tampered = dict(good)
    tampered["fields"] = dict(tampered["fields"], grade="F")
    clean, err = _validate(tampered)
    assert clean is None and "bad signature" in err


def test_signature_survives_runtime_state_ticks(box):
    _, ev = box
    good = _env(ev, source="signed")
    good["sig"] = sign_envelope(good, "test-secret-key")
    good["_state"] = {"shots_left": 1, "last_injected_at": time.time()}
    assert _validate(good)[0] is not None


def test_unreadable_keyfile_fails_closed(box, tmp_path):
    home, ev = box
    (home / "producers.yaml").write_text(
        "locked:\n  templates: [cycle_report]\n"
        f"  evidence_root: {home / 'evidence' / 'test'}\n"
        "  secret_file: /nonexistent/key\n")
    clean, err = _validate(_env(ev, source="locked"))
    assert clean is None and "unreadable" in err
