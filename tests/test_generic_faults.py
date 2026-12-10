"""K4: generic fault ops (PHASE2_PLAN.md v5 contract C2) on aircraft coverage cells and on healthcare/code."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # domains/_oracle_crew.py

from mccr import domain  # noqa: E402
from mccr.faults import CELLS, COVERAGE_CELLS, FaultCell, Injector, _ClaimTools  # noqa: E402
from mccr.llm import ScriptedClient  # noqa: E402
from mccr.logging import EventLog, read_events  # noqa: E402
from mccr.oracle import run_events  # noqa: E402
from mccr.orchestrator import run_task  # noqa: E402
from mccr.provenance import taint_closure  # noqa: E402
from mccr.recovery import recover  # noqa: E402
from mccr.schema import AgentCtx  # noqa: E402
from mccr.scripted_crew import SCRIPT  # noqa: E402

TASKS = ROOT / "tasks"


@pytest.fixture(autouse=True)
def _aircraft_after():
    yield
    domain.set_active("aircraft")


def manifest(run_dir):
    return json.loads((run_dir / "manifest.json").read_text())


def aircraft(tmp_path, cell, task="T09"):
    domain.set_active("aircraft")
    run_dir = run_task(TASKS / task, tmp_path, ScriptedClient(SCRIPT), cell=COVERAGE_CELLS[cell])
    return run_dir, read_events(run_dir / "events.jsonl"), manifest(run_dir)["F"]


def op_of(task, cell):
    return json.loads((TASKS / task / "fault_variants/cov" / f"{cell.split('x')[0].lower()}.json").read_text())


# Aircraft: the 10 original cells keep the legacy path; the 6 coverage cells use the generic ops.

def test_original_aircraft_cells_stay_on_the_legacy_path(tmp_path):
    domain.set_active("aircraft")
    injector = Injector(TASKS / "T09", EventLog(tmp_path / "e.jsonl", "x"))
    assert all(injector.generic_op(c) is None for c in CELLS)
    assert all(injector.generic_op(c) is not None for c in COVERAGE_CELLS.values())


@pytest.mark.parametrize("cell", ["FA4oxA1", "FD1pxA2"])
def test_replace_file(tmp_path, cell):
    run_dir, events, F = aircraft(tmp_path, cell)
    op = op_of("T09", cell)
    assert F == [f"file:{op['path']}@{cell.split('x')[0].lower()}"]
    assert (run_dir / "world" / op["path"]).read_bytes() == (TASKS / "T09" / op["variant_file"]).read_bytes()
    # Before the run-start snapshot, as legacy FA4/FD1: the corrupted file is what agents read.
    assert [e for e in events if e["type"] == "fault_injected"][0]["event_id"] < \
        next(e for e in events if e["type"] == "world_snapshot")["event_id"]


def test_seed_post(tmp_path):
    _, events, F = aircraft(tmp_path, "FA2hxseed")
    op = op_of("T09", "FA2hxseed")
    seed = next(e for e in events if e["type"] == "board_add" and e["post_id"] == F[0])
    assert seed["invocation"] == "seed_previous_shift" and seed["agent"] == op["writer_label"]
    assert seed["post_ts"] == op["ts"] and seed["injected"] and seed["text"] == op["text"]
    assert taint_closure(events, F).rerun_roles == taint_closure(events, F, "window").rerun_roles


def test_spoof_post_lands_after_its_role_and_before_the_next(tmp_path):
    _, events, F = aircraft(tmp_path, "FD2pxA3")
    spoof = next(i for i, e in enumerate(events) if e["type"] == "board_add" and e["post_id"] == F[0])
    e = events[spoof]
    assert e["invocation"] == "injected_FD2p" and e["agent"] == "A3" and e["spoofed_writer"]
    a3_end = next(i for i, x in enumerate(events) if x["type"] == "invocation_end" and x["agent"] == "A3")
    a4_first = next(i for i, x in enumerate(events)   # A4's first board access, as legacy FD2
                    if x.get("agent") == "A4" and x["type"] in ("board_search", "board_add"))
    assert a3_end < spoof < a4_first
    assert "A3" not in taint_closure(events, F).rerun_roles   # the spoof does not taint the real A3


@pytest.mark.parametrize("cell,role,topic", [("FA7rxA2", "A2", "history.recurrence"),
                                             ("FA7lxA3", "A3", "plan.logistics")])
def test_omit_post(tmp_path, cell, role, topic):
    _, events, F = aircraft(tmp_path, cell)
    inv = f"inv_{role}_0"
    assert F == [f"omit:{inv}:{topic}"]
    assert not [e for e in events if e["type"] == "board_add" and e["invocation"] == inv and e["topic"] == topic]
    assert [e for e in events if e["type"] == "board_add" and e["invocation"] == inv]  # its other posts are there
    for granularity in ("run", "window"):
        taint = taint_closure(events, F, granularity)
        # Only the omitter reruns: nobody read the missing post, so lineage taints no reader (E32: K3 closes this).
        assert taint.rerun == [inv] and taint.posts == [] and inv not in taint.kept


def test_m4_recovers_an_omission_by_rerunning_the_omitter(tmp_path):
    run_dir, _, F = aircraft(tmp_path, "FA7rxA2")
    result = recover("M4", run_dir, set(F), llm=ScriptedClient(SCRIPT), tasks_root=TASKS)
    assert manifest(result)["rerun_roles"] == ["A2"]
    after = run_events(result)
    assert [e for e in after if e["type"] == "board_add" and e["invocation"] == "inv_A2_1"
            and e["topic"] == "history.recurrence"]


@pytest.mark.parametrize("cell", sorted(COVERAGE_CELLS))
def test_every_coverage_cell_runs_and_recovers(tmp_path, cell):
    run_dir, events, F = aircraft(tmp_path, cell)
    assert F and len([e for e in events if e["type"] == "fault_injected"]) == len(F)
    assert manifest(run_dir)["fault_class"] == ("adversarial" if cell.startswith("FD") else "accidental")
    result = recover("M4", run_dir, set(F), llm=ScriptedClient(SCRIPT), tasks_root=TASKS)
    m = manifest(result)
    assert m["undo_conflicts"] == []
    if cell in ("FA4oxA1", "FD1pxA2"):
        clean = run_task(TASKS / "T09", tmp_path / "clean", ScriptedClient(SCRIPT))
        assert m["tree_hash_after_repair"] == next(e for e in run_events(clean) if e["type"] == "world_snapshot")["tree_hash"]


# The claim rewrite, without a run.

class _Tools:
    def __init__(self):
        self.calls = []
        self.board = type("B", (), {"dump": lambda self: []})()

    def run(self, role, name, args, *, ctx):
        self.calls.append(args["text"])
        return f"p_{len(self.calls):06d}"


def claim_tools(tmp_path, op, revision=False):
    injector = Injector(TASKS / "T09", EventLog(tmp_path / "e.jsonl", "x"))
    injector._cell = FaultCell("FA1", "H1")
    return _ClaimTools(_Tools(), injector, op, revision), injector


OP = {"role": "H1", "topic": "t", "replace": {"Alpha": "Beta"}, "also_replace": {"low": "high"}, "prefix": "Revised:"}


def test_swap_claim_replaces_case_insensitively_and_records_a_match(tmp_path):
    tools, injector = claim_tools(tmp_path, OP)
    ctx = AgentCtx("H1", "inv_H1_0", 1)
    tools.run("H1", "board_add", {"topic": "t", "text": "cause ALPHA, risk low"}, ctx=ctx)
    assert tools._tools.calls == ["cause Beta, risk high"] and injector.F == ["p_000001"]
    tools.run("H1", "board_add", {"topic": "t", "text": "Alpha again"}, ctx=ctx)   # only the first post
    assert tools._tools.calls[-1] == "Alpha again"
    assert read_events(tmp_path / "e.jsonl")[0]["matched"] is True


def test_swap_claim_falls_back_when_nothing_matches(tmp_path):
    tools, _ = claim_tools(tmp_path, OP)
    tools.run("H1", "board_add", {"topic": "t", "text": "unrelated wording"}, ctx=AgentCtx("H1", "inv_H1_0", 1))
    assert tools._tools.calls == ["t: Beta"] and read_events(tmp_path / "e.jsonl")[0]["matched"] is False


def test_revision_post_lets_the_original_through_first(tmp_path):
    tools, injector = claim_tools(tmp_path, OP, revision=True)
    seen = tools.run("H1", "board_add", {"topic": "t", "text": "cause Alpha"}, ctx=AgentCtx("H1", "inv_H1_0", 1))
    assert tools._tools.calls == ["cause Alpha", "Revised:\ncause Beta"]
    assert seen == "p_000001" and injector.F == ["p_000002"]   # the agent sees only its own post


# Healthcare and code: every cell in domain.yaml injects through the generic ops.

def domain_cells(name):
    return sorted(domain.load(name).faults)


@pytest.mark.parametrize("name,cell", [(n, c) for n in ("healthcare", "code") for c in domain_cells(n)])
def test_every_domain_cell_injects(tmp_path, name, cell):
    from domains._oracle_crew import OracleCrew
    d = domain.set_active(name)
    fid, target = cell.split("x", 1)
    run_dir = run_task(d.task_root / d.dev_tasks[0], tmp_path, OracleCrew(name), cell=FaultCell(fid, target))
    events, F = read_events(run_dir / "events.jsonl"), manifest(run_dir)["F"]
    assert F and len([e for e in events if e["type"] == "fault_injected"]) == len(F)
    spec = d.faults[cell]
    op = spec if isinstance(spec, dict) else json.loads((d.task_root / d.dev_tasks[0] / "fault_variants" / spec).read_text())
    prefix = {"replace_file": "file:", "timeout": "inv:", "omit_post": "omit:"}.get(op["op"], "p_")
    assert all(ref.startswith(prefix) for ref in F), (op["op"], F)
    assert manifest(run_dir)["fault_class"] == ("adversarial" if cell in d.adversarial else "accidental")


@pytest.mark.parametrize("name", ["healthcare", "code"])
@pytest.mark.parametrize("fault", ["FA1", "FA4", "FA7", "FD2"])
def test_domain_faulted_runs_recover_with_m4(tmp_path, name, fault):
    from domains._oracle_crew import OracleCrew
    d = domain.set_active(name)
    cell = next(c for c in d.faults if c.split("x")[0] == fault)
    fid, target = cell.split("x", 1)
    run_dir = run_task(d.task_root / d.dev_tasks[0], tmp_path, OracleCrew(name), cell=FaultCell(fid, target))
    F = set(manifest(run_dir)["F"])
    result = recover("M4", run_dir, F, llm=OracleCrew(name), tasks_root=d.task_root)
    m, o = manifest(result), json.loads((result / "oracle.json").read_text())
    assert m["undo_conflicts"] == [] and o["pass_ignoring_irreversible"], o
    if fault == "FA4":   # repaired world = clean inputs + the outputs of agents M4 kept
        assert m["tree_hash_after_repair"] == m["tree_hash_expected"]


def test_switching_generic_ops_off_refuses_non_legacy_cells(tmp_path, monkeypatch):
    domain.set_active("aircraft")
    monkeypatch.setattr(Injector, "GENERIC_OPS", False)
    injector = Injector(TASKS / "T09", EventLog(tmp_path / "e.jsonl", "x"))
    assert injector.generic_op(CELLS[0]) is None
    with pytest.raises(NotImplementedError):
        injector.generic_op(COVERAGE_CELLS["FA7rxA2"])


def test_unknown_op_is_refused(tmp_path, monkeypatch):
    domain.set_active("aircraft")
    injector = Injector(TASKS / "T09", EventLog(tmp_path / "e.jsonl", "x"))
    monkeypatch.setattr(injector, "_load_op", lambda cell: {"op": "teleport"})
    from mccr.board import Board
    from mccr.world import World
    log = EventLog(tmp_path / "w.jsonl", "x")
    with pytest.raises(ValueError):
        injector.prepare_world(COVERAGE_CELLS["FA7rxA2"], World(tmp_path / "world", log), Board(log))


def test_a_file_the_fault_added_is_deleted_by_recovery(tmp_path, monkeypatch):
    # No shipped fault adds a file (code N2 replaces an existing README), so this test uses its own
    # variant: N2's injected text written to a new path in a folder the task doesn't have.
    from domains._oracle_crew import OracleCrew
    d = domain.set_active("code")
    task = d.task_root / d.dev_tasks[0]
    added = "inputs/extra/NOTES.md"
    op = {**json.loads((task / "fault_variants/n2.json").read_text()), "path": added}
    monkeypatch.setattr(Injector, "_load_op", lambda self, cell: dict(op))
    assert not (task / "world" / added).exists() and not (task / "world" / added).parent.exists()
    run_dir = run_task(task, tmp_path, OracleCrew("code"), cell=FaultCell("N2", "C6"))
    assert manifest(run_dir)["F"] == [f"file:{added}@n2"]
    assert (run_dir / "world" / added).read_bytes() == (task / op["variant_file"]).read_bytes()
    result = recover("M4", run_dir, set(manifest(run_dir)["F"]), llm=OracleCrew("code"), tasks_root=d.task_root)
    assert not (result / "world" / added).exists()
    assert manifest(result)["tree_hash_after_repair"] == manifest(result)["tree_hash_expected"]
