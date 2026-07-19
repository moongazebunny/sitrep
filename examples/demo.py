"""Offline demo: set up a throwaway sitrep home, drop two envelopes, print
the briefing an agent would receive, ack the attention item, show the empty
box. No network, no model, no dependencies."""
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
DATA = Path("demo-data")
os.environ["SITREP_HOME"] = str(DATA)

shutil.rmtree(DATA, ignore_errors=True)
(DATA / "templates").mkdir(parents=True)
(DATA / "evidence" / "night-job").mkdir(parents=True)
for t in ("cycle_report.md", "knowledge_drop.md"):
    shutil.copy(HERE / "templates" / t, DATA / "templates" / t)
(DATA / "producers.yaml").write_text(
    "night-job:\n  templates: [cycle_report]\n"
    f"  evidence_root: {DATA / 'evidence' / 'night-job'}\n"
    "watcher:\n  templates: [knowledge_drop]\n"
    f"  evidence_root: {DATA / 'evidence' / 'night-job'}\n")
report = DATA / "evidence" / "night-job" / "run.md"
report.write_text("three tasks ran; the third failed on a timeout\n")

from sitrep import ack, read_brief, submit  # noqa: E402

ok, msg = submit({
    "source": "night-job", "template": "cycle_report",
    "shots": 3, "ttl_hours": 24,
    "fields": {"hhmm": time.strftime("%H:%M"), "grade": "B",
               "done": 2, "total": 3, "report_path": str(report)},
    "body": "the timeout smells like the upstream API, not our code",
})
print(msg, "\n")
submit({
    "source": "watcher", "template": "knowledge_drop",
    "priority": "available", "shots": 2, "ttl_hours": 24,
    "fields": {"updated": time.strftime("%H:%M"),
               "topic": "competitor changed their pricing page",
               "reference_path": str(report)},
})

print("=== what the agent's next turn receives ===")
print(read_brief(), "\n")

item = next((DATA / "inbox").glob("*-night-job-*.json")).stem
print(f"=== the agent digests it, then: ack {item} ===")
print(ack(item)[1])
print("briefing now:", repr(read_brief()[:60] or "(attention item gone)"))
