"""The Phase 2 replay export (scripts/export_final_replay.py) on scripted runs: no API, no runs/ folder needed."""
import json
from pathlib import Path

from export_final_replay import STORY, TEMPLATE, PLACEHOLDER, export_run

from mccr.faults import CELLS_BY_NAME, COVERAGE_CELLS
from mccr.llm import ScriptedClient
from mccr.orchestrator import run_task
from mccr.recovery import recover
from mccr.scripted_crew import SCRIPT

TASKS = Path(__file__).resolve().parents[1] / "tasks"


def _faulted(tmp_path, cell):
    source = run_task(TASKS / "T03", tmp_path, ScriptedClient(SCRIPT), cell=cell)
    return source, set(json.loads((source / "manifest.json").read_text())["F"])


def test_selective_shows_the_plan_kept_agents_and_the_removed_notes(tmp_path):
    source, F = _faulted(tmp_path, CELLS_BY_NAME["FA1xA1"])
    m4 = export_run(recover("M4", source, F, llm=ScriptedClient(SCRIPT), tasks_root=TASKS), "aircraft")
    plan = [e for e in m4["events"] if e["type"] == "m4_plan"]
    assert plan and plan[0]["big"] and m4["plan"]["kept"] and m4["plan"]["rerun"]
    assert not set(m4["plan"]["kept"]) & set(m4["plan"]["rerun"])
    removed = [e for e in m4["events"] if e["type"] == "board_tombstone"]
    assert removed and set(F) <= set(removed[0]["ids"])
    # Notes written by the rerun agents are the recovery's own work, never shown as affected.
    assert not any(e["tainted"] for e in m4["events"] if e["type"] == "board_add" and e["phase"] == "recovery")
    end = m4["events"][-1]
    assert end["type"] == "run_end" and end["cap"].startswith("Final result:")
    assert m4["verdict"]["calls"] >= 0 and set(m4["names"]) == set(m4["roles"])


def test_the_replay_check_appears_as_steps_for_a_dropped_note(tmp_path):
    source, F = _faulted(tmp_path, COVERAGE_CELLS["FA7rxA2"])
    rc = export_run(recover("M4-rc", source, F, llm=ScriptedClient(SCRIPT), tasks_root=TASKS), "aircraft")
    assert rc["omit"] and rc["plan"]["rerun"] == ["A2"]
    checks = [e for e in rc["events"] if e["type"] == "rc_check"]
    assert checks and all(e["cap"].startswith("Replay check:") for e in checks)


def test_the_story_and_template_fit_together():
    assert PLACEHOLDER in TEMPLATE.read_text()
    assert len(STORY) == 8 and all(s["runs"] and s["notice"] and s["case"] and s["right"] for s in STORY)
    assert all(len(s["methods"]) == len(s["runs"]) for s in STORY)
    for scene in STORY:
        for rel, part in scene["runs"]:
            assert part in {"main", "after", "recovery"} and (part == "recovery") == ("__recovered_" in rel)
