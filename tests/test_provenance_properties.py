"""K10: property and metamorphic tests of the taint closure on random event logs (Hypothesis).

The hand-written tests check chosen cases; these check the rules the closure must satisfy on any log:

- closed:      a crew invocation that reads a tainted post or file is tainted from that read on, and its
               outputs from then on (all of them under "run") are tainted;
- justified:   every tainted invocation starts at a tainted read, at writing a post in F, or because F
               names it missing (`inv:`); nothing is tainted without a cause (least fixpoint);
- monotone:    a larger F never taints or reruns less;
- idempotent:  adding the tainted posts to F changes nothing;
- window ⊆ run: L-window tombstones and reruns a subset of what L-run does;
- RC only adds: retrieval-closure reruns a superset of the window closure;
- metamorphic: a post nobody reads, or renaming every event id, changes nothing else.

Logs are generated as a crew run: A1..A5 in order (sometimes a second A1 invocation after a timeout), each
doing a few reads and outputs. Searches return posts already on the board; file reads see the current
version of a file.
"""
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

import pytest

from mccr import domain
from mccr.provenance import CREW, ROLE_TOPICS, retrieval_closure, taint_closure

PATHS = ("inputs/fim.md", "inputs/mel.json", "outputs/work_order.json")
WORDS = ("valve", "leak", "pump", "duct", "fan", "hold", "release", "part", "order", "fault")
TOPICS = ("diagnosis.cause", "parts.availability", "history.recurrence", "vendor.notes",
          "plan.disposition", "plan.logistics", "status.work_order", "status.dispatch", "misc")
SETTINGS = settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])


@pytest.fixture(autouse=True)
def _aircraft():
    domain.set_active("aircraft")
    yield
    domain.set_active("aircraft")   # the domain tests below switch it; later test files expect aircraft


@st.composite
def logs(draw):
    """(events, post ids, file paths written or read, crew invocations) of a random crew run."""
    events, posts, versions = [], [], {p: f"h_{p}_0" for p in PATHS}
    n = 0

    def emit(inv, agent, kind, **fields):
        nonlocal n
        n += 1
        e = {"event_id": f"m_{n:06d}", "phase": "main", "type": kind, "invocation": inv, "agent": agent,
             "step": n, **fields}
        events.append(e)
        return e

    def add_post(inv, agent, injected=False):
        pid = f"p_{len(posts) + 1:06d}"
        text = " ".join(draw(st.lists(st.sampled_from(WORDS), min_size=1, max_size=4)))
        own = sorted(ROLE_TOPICS.get(agent, ()))   # mostly the role's own topics, so the completeness rule is exercised
        topic = draw(st.sampled_from(own * 3 + list(TOPICS))) if own else draw(st.sampled_from(TOPICS))
        emit(inv, agent, "board_add", post_id=pid, topic=topic, text=text,
             post_ts=f"2026-01-01T00:{n // 60:02d}:{n % 60:02d}+00:00", parents_run=[], parents_window=[], injected=injected)
        posts.append(pid)

    if draw(st.booleans()):                                   # an injector-seeded post (FA2-like)
        add_post("inv_seed_0", None, injected=True)
    invocations = []
    order = ["A1", "A1b", "A2", "A3", "A4", "A5"] if draw(st.booleans()) else list(CREW)
    for slot in order:
        agent = slot[:2]
        inv = f"inv_{agent}_{1 if slot.endswith('b') else 0}"
        invocations.append(inv)
        for _ in range(draw(st.integers(0, 6))):
            kind = draw(st.sampled_from(["search", "read", "post", "write", "send"] if agent == "A5"
                                        else ["search", "read", "post", "write"]))
            if kind == "search":
                k = draw(st.integers(1, 4))
                returned = draw(st.lists(st.sampled_from(posts), max_size=k, unique=True)) if posts else []
                emit(inv, agent, "board_search", query=" ".join(draw(st.lists(st.sampled_from(WORDS),
                                                                             min_size=1, max_size=3))),
                     k=k, returned_post_ids=returned)
            elif kind == "read":
                path = draw(st.sampled_from(PATHS))
                emit(inv, agent, "file_read", path=path, content_hash=versions[path], acl="allowed")
            elif kind == "post":
                add_post(inv, agent)
            elif kind == "write":
                path = draw(st.sampled_from(PATHS))
                new = f"h_{path}_{n + 1}"
                emit(inv, agent, "file_write", path=path, pre_hash=versions[path], post_hash=new)
                versions[path] = new
            else:
                emit(inv, agent, "external_send", msg_id=f"msg_{n + 1}")
        emit(inv, agent, "invocation_end", status="finished")
    return events, posts, invocations


@st.composite
def faults(draw, log):
    """A fault set F over a log: some posts, maybe a file, maybe a missing invocation, maybe an omission."""
    events, posts, invocations = log
    F = set(draw(st.lists(st.sampled_from(posts), max_size=3, unique=True))) if posts else set()
    if draw(st.integers(0, 3)) == 0:
        F.add(f"file:{draw(st.sampled_from(PATHS[:2]))}@x")
    if draw(st.integers(0, 5)) == 0:
        F.add(f"inv:{draw(st.sampled_from(invocations))}")
    if draw(st.integers(0, 5)) == 0:
        F.add(f"omit:{draw(st.sampled_from(invocations))}:misc")
    return F


@st.composite
def log_and_faults(draw):
    log = draw(logs())
    return log, draw(faults(log))


def tainted_reads(e, taint, F, versions_bad):
    if e["type"] == "board_search":
        return bool(set(e["returned_post_ids"]) & set(taint.posts))
    if e["type"] == "file_read":
        bad_paths = {r.removeprefix("file:").split("@")[0] for r in F if r.startswith("file:")}
        return e["path"] in bad_paths or (e["path"], e["content_hash"]) in versions_bad
    return False


def by_invocation(events):
    nodes = {}
    for e in events:
        if e["type"] in ("board_search", "file_read", "board_add", "file_write", "external_send", "invocation_end"):
            nodes.setdefault(e["invocation"], []).append(e)
    return nodes


def bad_versions(events, taint):
    writes = set(taint.writes)
    return {(e["path"], e["post_hash"]) for e in events if e["type"] == "file_write" and e["event_id"] in writes}


@SETTINGS
@given(log_and_faults(), st.sampled_from(["run", "window"]))
def test_closed_and_justified(case, granularity):
    (events, posts, invocations), F = case
    taint = taint_closure(events, F, granularity)
    nodes = by_invocation(events)
    vb = bad_versions(events, taint)
    missing = {r.removeprefix("inv:") for r in F if r.startswith("inv:")}
    for inv in invocations:
        evs = nodes.get(inv, [])
        start = taint.starts.get(inv)
        # Closed: the first tainted read (or write of a post in F) taints it from there on.
        trigger = next((k for k, e in enumerate(evs)
                        if tainted_reads(e, taint, F, vb) or (e["type"] == "board_add" and e["post_id"] in F)),
                       None)
        if trigger is not None:
            assert inv in taint.invocations and start <= trigger
        if start is None:
            continue
        for k, e in enumerate(evs):
            if granularity == "window" and k < start:
                continue
            if e["type"] == "board_add":
                assert e["post_id"] in taint.posts
            elif e["type"] == "file_write":
                assert e["event_id"] in taint.writes
            elif e["type"] == "external_send":
                assert e["event_id"] in taint.sends
        # Justified: a cause sits exactly at the start, unless F made it (or an earlier role) missing.
        if not missing:
            assert trigger == start


@SETTINGS
@given(log_and_faults(), st.data(), st.sampled_from(["run", "window"]))
def test_monotone_in_F(case, data, granularity):
    (events, posts, invocations), F = case
    bigger = F | data.draw(faults((events, posts, invocations)))
    small, large = taint_closure(events, F, granularity), taint_closure(events, bigger, granularity)
    assert set(small.invocations) <= set(large.invocations)
    assert set(small.rerun) <= set(large.rerun)
    assert set(small.posts) <= set(large.posts)
    assert set(small.writes) <= set(large.writes) and set(small.sends) <= set(large.sends)


@SETTINGS
@given(log_and_faults(), st.sampled_from(["run", "window"]))
def test_idempotent(case, granularity):
    (events, _, _), F = case
    once = taint_closure(events, F, granularity)
    again = taint_closure(events, F | set(once.posts), granularity)
    for field in ("invocations", "rerun", "kept", "kept_complete", "posts", "writes", "sends"):
        assert set(getattr(once, field)) == set(getattr(again, field)), field
    if granularity == "window":
        assert once.starts == again.starts


@SETTINGS
@given(log_and_faults())
def test_window_is_finer_than_run(case):
    (events, _, _), F = case
    run, window = taint_closure(events, F, "run"), taint_closure(events, F, "window")
    assert set(window.rerun) <= set(run.rerun)
    assert set(window.posts) <= set(run.posts)
    assert set(window.writes) <= set(run.writes)
    assert set(window.invocations) <= set(run.invocations)


@SETTINGS
@given(log_and_faults())
def test_retrieval_closure_only_adds(case):
    (events, _, _), F = case
    base = taint_closure(events, F, "window")
    rc = retrieval_closure(events, F, "window")
    assert set(base.rerun) <= set(rc.taint.rerun)
    assert set(base.posts) <= set(rc.taint.posts)
    assert rc.added == [inv for inv in rc.taint.rerun if inv not in base.rerun]


@SETTINGS
@given(log_and_faults(), st.sampled_from(["run", "window"]))
def test_an_unread_post_changes_nothing(case, granularity):
    (events, _, _), F = case
    before = taint_closure(events, F, granularity)
    extra = {"event_id": "m_999999", "phase": "main", "type": "board_add", "invocation": "inv_seed_9",
             "agent": None, "step": 0, "post_id": "p_999999", "topic": "misc", "text": "nobody reads this",
             "post_ts": "2026-01-02T00:00:00+00:00", "parents_run": [], "parents_window": [], "injected": True}
    after = taint_closure(events + [extra], F, granularity)
    assert before.to_dict() == after.to_dict()


@SETTINGS
@given(log_and_faults(), st.sampled_from(["run", "window"]))
def test_renaming_event_ids_changes_nothing_else(case, granularity):
    (events, _, _), F = case
    rename = {e["event_id"]: f"x_{i:06d}" for i, e in enumerate(reversed(events))}   # different ids, same order
    renamed = [{**e, "event_id": rename[e["event_id"]]} for e in events]
    a, b = taint_closure(events, F, granularity), taint_closure(renamed, F, granularity)
    assert [rename[w] for w in a.writes] == b.writes and [rename[s] for s in a.sends] == b.sends
    for field in ("invocations", "rerun", "kept", "kept_complete", "posts", "starts", "irreversible"):
        assert getattr(a, field) == getattr(b, field), field


# Board._parents index fix (K10): the logged parents of every post must equal the old full-log scan.

def old_parents(events, invocation):
    """Board._parents before K10: scan the whole log for the invocation's reads."""
    from mccr.board import _WRITE_EVENTS, _read_refs
    parents_run, parents_window = [], []
    for event in events:
        if event["invocation"] != invocation:
            continue
        if event["type"] in _WRITE_EVENTS:
            parents_window = []
        for ref in _read_refs(event):
            if ref not in parents_run:
                parents_run.append(ref)
            if ref not in parents_window:
                parents_window.append(ref)
    return parents_run, parents_window


def assert_parents_match_old_scan(run_dir):
    from mccr.logging import read_events
    for log in ("events.jsonl", "events_recovery.jsonl"):
        path = run_dir / log
        if not path.exists():
            continue
        events = read_events(path)
        for i, e in enumerate(events):
            if e["type"] == "board_add" and e["invocation"]:
                assert (e["parents_run"], e["parents_window"]) == old_parents(events[:i], e["invocation"]), e["event_id"]


def test_parents_index_matches_the_old_scan_on_every_scripted_cell(tmp_path):
    import json
    from pathlib import Path
    from mccr.faults import CELLS, COVERAGE_CELLS
    from mccr.llm import ScriptedClient
    from mccr.orchestrator import run_task
    from mccr.recovery import recover
    from mccr.scripted_crew import SCRIPT
    tasks = Path(__file__).resolve().parents[1] / "tasks"
    domain.set_active("aircraft")
    for cell in [None, *CELLS, *COVERAGE_CELLS.values()]:
        run_dir = run_task(tasks / "T09", tmp_path / (cell.name if cell else "clean"), ScriptedClient(SCRIPT), cell=cell)
        assert_parents_match_old_scan(run_dir)
        if cell is not None:
            F = set(json.loads((run_dir / "manifest.json").read_text())["F"])
            assert_parents_match_old_scan(recover("M4-rc", run_dir, F, llm=ScriptedClient(SCRIPT), tasks_root=tasks))


@pytest.mark.parametrize("name", ["healthcare", "code"])
def test_parents_index_matches_the_old_scan_in_other_domains(tmp_path, name):
    import importlib
    d = domain.set_active(name)
    from mccr.faults import FaultCell
    from mccr.orchestrator import run_task
    client = importlib.import_module(f"domains.{name}.scripted_crew").client
    for cell_name in list(d.faults)[:6]:
        fault_id, target = cell_name.split("x")
        run_dir = run_task(d.task_root / d.dev_tasks[0], tmp_path / cell_name, client(), cell=FaultCell(fault_id, target))
        assert_parents_match_old_scan(run_dir)
