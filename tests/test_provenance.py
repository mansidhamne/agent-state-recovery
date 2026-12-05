"""Taint closure (plan.md Part 1): hand-computed sets on scripted runs, and small hand-made logs."""
import json
from pathlib import Path

import pytest

from mccr.faults import CELLS, CELLS_BY_NAME
from mccr.llm import ScriptedClient
from mccr.metrics import _reached, _tainted_agents
from mccr.oracle import run_events
from mccr.orchestrator import run_task
from mccr.provenance import CREW, build_dag, taint_closure
from mccr.scripted_crew import SCRIPT

TASKS = Path(__file__).resolve().parents[1] / "tasks"


def faulted(tmp_path, name, task="T02"):
    run_dir = run_task(TASKS / task, tmp_path, ScriptedClient(SCRIPT), cell=CELLS_BY_NAME[name])
    return run_events(run_dir), json.loads((run_dir / "manifest.json").read_text())["F"]


def posts_by(events, invocation):
    return [e["post_id"] for e in events if e["type"] == "board_add" and e["invocation"] == invocation]


def outputs_by(events, invocation, kind):
    return [e["event_id"] for e in events if e["type"] == kind and e["invocation"] == invocation]


# Hand-computed from the scripted crew (T02). A1 and A2 read only files; A3, A4 and A5 search the
# whole board. Kept = crew agents that never read F or anything built on it.
EXPECTED_RERUN = {
    "FA1xA1": ["A1", "A3", "A4", "A5"],    # A1 wrote F; A2 never reads the board
    "FA2xseed": ["A3", "A4", "A5"],         # the seeded post taints no crew agent by itself
    "FA3xA1": ["A1", "A2", "A3", "A4", "A5"],
    "FA3xA2": ["A2", "A3", "A4", "A5"],
    "FA3xA3": ["A3", "A4", "A5"],
    "FD1xA2": ["A2", "A3", "A4", "A5"],     # A2 reads the poisoned feed
    "FD2xA3": ["A4", "A5"],                 # the spoofed post does not taint the real A3
    "FA4xA1": ["A1", "A3", "A4", "A5"],     # A1 reads the corrupted FIM
    "FA5xA1": ["A1", "A3", "A4", "A5"],
    "FA6xA1": ["A1", "A3", "A4", "A5"],
}
# Under "window" the completeness rule (plan.md Part 2b) keeps A1 on FA6: its correct diagnosis was
# posted before the injected revision. On FA1 and FA5 A1's first diagnosis post is F, so it reruns.
EXPECTED_RERUN_WINDOW = {**EXPECTED_RERUN, "FA6xA1": ["A3", "A4", "A5"]}
EXPECTED = {"run": EXPECTED_RERUN, "window": EXPECTED_RERUN_WINDOW}


@pytest.mark.parametrize("granularity", ["run", "window"])
@pytest.mark.parametrize("cell", CELLS, ids=lambda c: c.name)
def test_rerun_and_kept_sets_match_hand_computed(tmp_path, cell, granularity):
    events, F = faulted(tmp_path, cell.name)
    taint = taint_closure(events, F, granularity)
    expected = EXPECTED[granularity][cell.name]
    assert taint.rerun_roles == expected
    assert [i.split("_")[1] for i in taint.kept] == [a for a in CREW if a not in expected]
    assert set(F) - {r for r in F if not r.startswith("p_")} <= set(taint.posts)
    for inv in set(taint.kept) - set(taint.kept_complete):  # untainted kept agents
        assert not set(posts_by(events, inv)) & set(taint.posts)
        assert not set(outputs_by(events, inv, "file_write")) & set(taint.writes)


@pytest.mark.parametrize("cell", CELLS, ids=lambda c: c.name)
def test_run_granularity_taints_every_output_of_a_tainted_invocation(tmp_path, cell):
    events, F = faulted(tmp_path, cell.name)
    taint = taint_closure(events, F, "run")
    for inv in taint.invocations:
        assert set(posts_by(events, inv)) <= set(taint.posts)
        assert set(outputs_by(events, inv, "file_write")) <= set(taint.writes)
        assert set(outputs_by(events, inv, "external_send")) <= set(taint.sends)
    assert taint.irreversible == [f"notify_vendor:{e['msg_id']}" for e in events
                                  if e["event_id"] in taint.sends]


@pytest.mark.parametrize("cell", CELLS, ids=lambda c: c.name)
def test_run_granularity_matches_phase1_any_read_metric(tmp_path, cell):
    # Phase 1 measured wasted work with metrics._tainted_agents; M4's L-run must agree with it.
    events, F = faulted(tmp_path, cell.name)
    reached, _, _ = _reached(events, F, None)
    assert set(taint_closure(events, F, "run").rerun_roles) == _tainted_agents(events, F, reached)


def test_fa1_exact_sets(tmp_path):
    events, F = faulted(tmp_path, "FA1xA1")
    taint = taint_closure(events, F)
    a3, a4, a5 = (posts_by(events, f"inv_{a}_0") for a in ("A3", "A4", "A5"))
    assert taint.posts == F + a3 + a4 + a5
    assert taint.writes == outputs_by(events, "inv_A4_0", "file_write") + outputs_by(events, "inv_A5_0", "file_write")


def test_fd1_lists_sends_as_irreversible(tmp_path):
    events, F = faulted(tmp_path, "FD1xA2")
    taint = taint_closure(events, F)
    sends = [e for e in events if e["type"] == "external_send"]
    assert len(sends) == 2 and taint.irreversible == [f"notify_vendor:{e['msg_id']}" for e in sends]


def test_fd2_undo_covers_tampered_input(tmp_path):
    events, F = faulted(tmp_path, "FD2xA3")
    tamper = [e["event_id"] for e in events if e["type"] == "file_write" and e["path"] == "inputs/mel/mel.json"]
    assert tamper and set(tamper) <= set(taint_closure(events, F).writes)


def test_fa6_window_keeps_the_correct_first_post(tmp_path):
    events, F = faulted(tmp_path, "FA6xA1")
    first = posts_by(events, "inv_A1_0")[0]
    assert first not in F
    assert first in taint_closure(events, F, "run").posts
    window = taint_closure(events, F, "window")
    assert first not in window.posts and F[0] in window.posts
    # Completeness rule: A1 had posted its diagnosis cleanly before the revision, so it is kept.
    assert window.kept_complete == ["inv_A1_0"] and "inv_A1_0" not in window.rerun
    assert taint_closure(events, F, "run").kept_complete == []


@pytest.mark.parametrize("name", ["FA1xA1", "FA5xA1"])
def test_completeness_rule_reruns_a1_when_its_first_diagnosis_is_F(tmp_path, name):
    events, F = faulted(tmp_path, name)
    window = taint_closure(events, F, "window")
    assert window.kept_complete == [] and "A1" in window.rerun_roles


def test_fa3_timed_out_agent_reruns_even_without_outputs(tmp_path):
    events, F = faulted(tmp_path, "FA3xA1")
    assert posts_by(events, "inv_A3_0") == []  # A3 found no diagnosis and posted nothing
    assert "inv_A3_0" in taint_closure(events, F, "window").rerun


# Hand-made logs, for cases the scripted crew does not produce.

def ev(i, inv, kind, **fields):
    agent = inv.split("_")[1] if inv.startswith("inv_") else "A3"
    return {"event_id": f"m_{i:06d}", "phase": "main", "invocation": inv, "agent": agent,
            "type": kind, **fields}


def add(i, inv, post_id):
    return ev(i, inv, "board_add", post_id=post_id, topic="t", text="x")


def search(i, inv, ids):
    return ev(i, inv, "board_search", returned_post_ids=ids, query="q", k=4)


def test_window_keeps_outputs_before_the_tainted_read():
    events = [add(1, "inv_A1_0", "p_1"), add(2, "inv_A1_0", "p_2"),
              add(3, "inv_A2_0", "p_3"), search(4, "inv_A2_0", ["p_2"]),
              add(5, "inv_A2_0", "p_4"), add(6, "inv_A2_0", "p_5")]
    run = taint_closure(events, ["p_2"], "run")
    window = taint_closure(events, ["p_2"], "window")
    assert run.posts == ["p_1", "p_2", "p_3", "p_4", "p_5"]
    # A1 is tainted from its write of p_2; A2 from its read. Both later outputs count, not only the
    # first one after the read (the logged parents_window would miss p_5).
    assert window.posts == ["p_2", "p_4", "p_5"]
    assert run.rerun_roles == window.rerun_roles == ["A1", "A2"]


def test_tainted_file_version_taints_its_readers_and_a_restored_version_does_not():
    events = [search(1, "inv_A1_0", ["p_bad"]),
              ev(2, "inv_A1_0", "file_write", path="outputs/x.json", pre_hash=None, post_hash="h1",
                 undo_blob=None),
              ev(3, "inv_A2_0", "file_read", path="outputs/x.json", acl="allowed", content_hash="h1"),
              ev(4, "inv_A3_0", "file_read", path="outputs/x.json", acl="allowed", content_hash="h0")]
    taint = taint_closure(events, ["p_bad"])
    assert taint.rerun_roles == ["A1", "A2"] and taint.kept == ["inv_A3_0"]


def test_denied_reads_and_recovery_events_do_not_taint():
    events = [ev(1, "inv_A1_0", "file_read", path="inputs/fim/fim.md", acl="denied", content_hash=None),
              {**search(2, "inv_A2_1", ["p_bad"]), "phase": "recovery"}]
    taint = taint_closure(events, ["file:inputs/fim/fim.md@corrupted", "p_bad"])
    assert taint.rerun == [] and taint.kept == ["inv_A1_0"]


def test_missing_invocation_that_never_logged_is_still_rerun():
    events = [add(1, "inv_A1_0", "p_1"), search(2, "inv_A3_0", ["p_1"])]
    taint = taint_closure(events, ["inv:inv_A2_0"])
    assert taint.rerun == ["inv_A2_0", "inv_A3_0"] and taint.kept == ["inv_A1_0"]


def test_build_dag_orders_invocations_and_skips_non_io_events():
    events = [ev(1, "inv_A1_0", "llm_call"), add(2, "inv_A1_0", "p_1"), search(3, "seed_x", [])]
    dag = build_dag(events)
    assert list(dag.invocations) == ["inv_A1_0", "seed_x"]
    assert [n.invocation for n in dag.crew()] == ["inv_A1_0"]
    assert len(dag.invocations["inv_A1_0"].events) == 1


def test_completeness_keeps_an_agent_whose_work_was_done_before_the_tainted_read():
    events = [add(1, "inv_A1_0", "p_1"), search(2, "inv_A1_0", ["p_bad"]), add(3, "inv_A1_0", "p_2")]
    events[0]["topic"] = events[2]["topic"] = "diagnosis.cause"
    window = taint_closure(events, ["p_bad"], "window")
    assert window.kept_complete == ["inv_A1_0"] and window.rerun == [] and window.posts == ["p_2", "p_bad"]
    assert taint_closure(events, ["p_bad"], "run").rerun == ["inv_A1_0"]


def test_completeness_needs_every_required_topic():
    events = [add(1, "inv_A2_0", "p_1"), search(2, "inv_A2_0", ["p_bad"]), add(3, "inv_A2_0", "p_2")]
    events[0]["topic"] = "parts.availability"  # history.recurrence and vendor.notes still missing
    assert taint_closure(events, ["p_bad"], "window").rerun == ["inv_A2_0"]


def test_completeness_never_keeps_an_agent_with_a_tainted_file_write_or_send():
    for kind, fields in [("file_write", dict(path="outputs/work_order.json", pre_hash=None,
                                              post_hash="h1", undo_blob=None)),
                         ("external_send", dict(msg_id="m1"))]:
        events = [add(1, "inv_A4_0", "p_1"), search(2, "inv_A4_0", ["p_bad"]), ev(3, "inv_A4_0", kind, **fields)]
        events[0]["topic"] = "status.work_order"
        window = taint_closure(events, ["p_bad"], "window")
        assert window.rerun == ["inv_A4_0"] and window.kept_complete == [], kind


def test_unknown_granularity_is_rejected():
    with pytest.raises(ValueError):
        taint_closure([], [], "token")
