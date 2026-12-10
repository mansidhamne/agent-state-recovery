"""K3: retrieval-closure and the omission rule (mode M4-rc), PHASE2_PLAN.md v5 sections 3 and 6."""
import json
from pathlib import Path

import pytest

from mccr import domain
from mccr.faults import CELLS, COVERAGE_CELLS
from mccr.llm import ScriptedClient
from mccr.logging import read_events
from mccr.oracle import run_events
from mccr.orchestrator import run_task
from mccr.provenance import replay_fidelity, replay_search, retrieval_closure, taint_closure
from mccr.recovery import MODES, recover
from mccr.scripted_crew import SCRIPT

TASKS = Path(__file__).resolve().parents[1] / "tasks"


@pytest.fixture(autouse=True)
def _aircraft():
    domain.set_active("aircraft")
    yield
    domain.set_active("aircraft")


def faulted(tmp_path, cell, task):
    run_dir = run_task(TASKS / task, tmp_path, ScriptedClient(SCRIPT), cell=cell)
    return run_dir, set(json.loads((run_dir / "manifest.json").read_text())["F"])


def manifest(run_dir):
    return json.loads((run_dir / "manifest.json").read_text())


def oracle(run_dir):
    return json.loads((run_dir / "oracle.json").read_text())


# Replay fidelity: a replay on the original board reproduces every logged search exactly.

@pytest.mark.parametrize("cell", [*CELLS, *COVERAGE_CELLS.values()], ids=lambda c: c.name)
def test_replay_reproduces_every_logged_search(tmp_path, cell):
    run_dir, _ = faulted(tmp_path, cell, "T09")
    searches, mismatches = replay_fidelity(read_events(run_dir / "events.jsonl"))
    assert searches > 0 and mismatches == []


# A phantom read, by hand: hiding a post the agent never got still changes its top result
# (BM25 term weights depend on every post). Found by search over a small vocabulary.

def post(i, inv, text):
    agent = inv.split("_")[1]
    return {"event_id": f"m_{i:06d}", "phase": "main", "type": "board_add", "invocation": inv, "agent": agent,
            "step": 0, "post_id": f"p_{i:06d}", "topic": "t", "text": text,
            "post_ts": f"2026-01-01T00:00:{i:02d}+00:00", "parents_run": [], "parents_window": [],
            "injected": False}


def phantom_log():
    events = [post(1, "inv_A1_0", "leak valve"), post(2, "inv_A2_0", "fan valve"),
              post(3, "inv_A2_0", "duct"), post(4, "inv_A2_0", "leak valve duct")]
    events.append({"event_id": "m_000005", "phase": "main", "type": "board_search", "invocation": "inv_A3_0",
                   "agent": "A3", "step": 1, "query": "duct", "k": 1, "returned_post_ids": ["p_000004"]})
    events.append({"event_id": "m_000006", "phase": "main", "type": "board_add", **{
        k: v for k, v in post(7, "inv_A3_0", "plan from duct").items() if k not in ("event_id", "phase", "type")}})
    return events


def test_phantom_read_is_caught_by_retrieval_closure():
    events = phantom_log()
    assert replay_search(events, 4) == ["p_000004"]                       # fidelity on the hand-made log
    assert replay_search(events, 4, hidden={"p_000001"}) == ["p_000002"]  # hiding p_000001 changes the result
    base = taint_closure(events, ["p_000001"], "window")
    assert base.rerun == ["inv_A1_0"] and "inv_A3_0" in base.kept       # lineage: A3 never read p_000001
    rc = retrieval_closure(events, ["p_000001"], "window")
    assert rc.added == ["inv_A3_0"] and rc.taint.rerun == ["inv_A1_0", "inv_A3_0"]
    assert rc.changed[0]["logged"] == ["p_000004"] and rc.changed[0]["replayed"] == ["p_000002"]
    assert "p_000007" in rc.taint.posts                                   # A3's later post is hidden too


def test_seeds_taint_an_invocation_from_the_given_event():
    events = phantom_log()
    taint = taint_closure(events, ["p_000001"], "window", seeds={"inv_A3_0": 1})
    assert "inv_A3_0" in taint.rerun and taint.starts["inv_A3_0"] == 1 and "p_000007" in taint.posts


# The omission rule: M4-rc reruns the agents that would have found an omitted post.

def test_m4_rc_catches_an_omission_that_m4_window_misses(tmp_path):
    run_dir, F = faulted(tmp_path, COVERAGE_CELLS["FA7rxA2"], "T09")
    assert not oracle(run_dir)["pass"]                                    # the omission changed the answer
    window = recover("M4-window", run_dir, F, llm=ScriptedClient(SCRIPT), tasks_root=TASKS)
    rc = recover("M4-rc", run_dir, F, llm=ScriptedClient(SCRIPT), tasks_root=TASKS)
    assert manifest(window)["rerun_roles"] == ["A2"] and not oracle(window)["pass"]
    m = manifest(rc)
    assert m["rerun_roles"] == ["A2", "A3", "A4", "A5"] and m["rc_dynamic_added"] == ["A3", "A4", "A5"]
    assert m["rc_static_added"] == [] and m["rc_added"] == 3 and oracle(rc)["pass"]
    checks = [e for e in run_events(rc) if e["type"] == "rc_check"]
    a3 = next(e for e in checks if e["agent"] == "A3")
    assert a3["changed"] and set(a3["replayed"]) - set(a3["logged"])     # a new post (the rewritten one) appeared


@pytest.mark.parametrize("cell", [*CELLS, *COVERAGE_CELLS.values()], ids=lambda c: c.name)
def test_retrieval_closure_only_adds_reruns(tmp_path, cell):
    run_dir, F = faulted(tmp_path, cell, "T09")
    window = recover("M4-window", run_dir, F, llm=ScriptedClient(SCRIPT), tasks_root=TASKS)
    rc = recover("M4-rc", run_dir, F, llm=ScriptedClient(SCRIPT), tasks_root=TASKS)
    assert set(manifest(window)["rerun_roles"]) <= set(manifest(rc)["rerun_roles"])
    assert oracle(rc)["pass_ignoring_irreversible"] or not oracle(window)["pass_ignoring_irreversible"]
    assert manifest(rc)["undo_conflicts"] == []


def test_m4_rc_is_a_window_mode_with_its_own_rerun_step():
    spec = MODES["M4-rc"]
    assert spec.granularity == "window" and spec.rerun == "tainted_rc" and spec.uses_taint
    assert spec.board == "tombstone_tainted" and spec.world == "undo_tainted"
