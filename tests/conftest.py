import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def box(tmp_path, monkeypatch):
    """A throwaway sitrep home with one keyless and one keyed producer,
    the cycle_report template, and an evidence file."""
    monkeypatch.setenv("SITREP_HOME", str(tmp_path))
    (tmp_path / "inbox").mkdir()
    (tmp_path / "templates").mkdir()
    ev_dir = tmp_path / "evidence" / "test"
    ev_dir.mkdir(parents=True)
    (tmp_path / "keys").mkdir()
    (tmp_path / "keys" / "signed.key").write_text("test-secret-key\n")
    (tmp_path / "sitrep.yaml").write_text(
        "max_tokens: 700\nshot_debounce_seconds: 0\nescalation_mode: notify\n")
    (tmp_path / "producers.yaml").write_text(
        "test:\n  templates: [cycle_report]\n"
        f"  evidence_root: {ev_dir}\n  max_pending: 3\n"
        "signed:\n  templates: [cycle_report]\n"
        f"  evidence_root: {ev_dir}\n  max_pending: 3\n"
        f"  secret_file: {tmp_path / 'keys' / 'signed.key'}\n")
    src = Path(__file__).resolve().parent.parent / "templates" / "cycle_report.md"
    (tmp_path / "templates" / "cycle_report.md").write_text(src.read_text())
    ev = ev_dir / "r.md"
    ev.write_text("evidence body")
    return tmp_path, ev
