"""Recovery modes: the Phase 1 baselines (doc section 10) and selective recovery (doc section 11).

Every recovery starts from a finished faulted run and leaves it untouched (invariant I6): it works on a
copy in a new sibling directory `<run>__recovered_<mode>`. The injector is off for every rerun, so a
fault comes back only if the mode leaves its cause in place (a bad post on the board, a bad file).

How the modes are organised
---------------------------
All modes except M3 run the same pipeline, `recover()`:

    copy run -> rebuild board and world from the log -> [taint closure]
             -> repair the board -> repair the world -> [log the m4_plan event]
             -> rerun agents -> write manifest -> grade with the oracle

A mode is one row in `MODES` that picks one option for each of three steps:

    board   what happens to the shared board before the reruns
        "keep"               leave every post live (M1)
        "wipe"               tombstone every live post (M2)
        "tombstone_tainted"  tombstone only the posts the taint closure marks (M4 family)
    world   what happens to the run's files before the reruns
        "keep"               leave them as the faulted run left them
        "restore_snapshot"   restore the run-start snapshot, then replace faulty inputs (M2)
        "undo_tainted"       undo the tainted file writes newest first, then replace faulty inputs (M4)
    rerun   which agents run again (attempt 1), always in crew order
        "all"                all five
        "tainted"            only the roles the taint closure marks
        "tainted_rc"         retrieval-closure (K3): the taint plus agents whose replayed searches
                             change once tainted posts are hidden (before reruns), and, walking the
                             crew in order, any kept agent whose searches change once earlier reruns
                             have written (an omitted post rewritten); see _rerun_with_rc

"Replace faulty inputs" copies the task's clean version over a file named in F (FA4's FIM, FD1's
vendor feed). Those files were corrupted before the run began, so no logged write exists to undo.

A mode that uses the taint closure (any "tainted" option) must name its `granularity` ("run" or
"window", see provenance.py); the other modes must not. `RecoveryMode` checks this.

To add, remove or change a mode
-------------------------------
- Add: append a `RecoveryMode` row to `MODES`. If it needs a new kind of step, add the option to the
  matching `Literal` type and a branch in `_repair_board`, `_repair_world` or `_roles_to_rerun`.
- Remove: delete its row.
- Change: edit its row, or the step function that implements the option.
- Then (plan.md Part 3) list the mode in `metrics._RECOVERY_MODES`, `scripts/run_matrix.py` and
  `scripts/report_tables.py`, and add a test in `tests/test_recovery.py`.

M3 (always-verify) is not a recovery of the faulted run: it is a fresh run with a verifier, so it
sits outside `MODES` in `FRESH_RUN_MODES`.

What a taint-based recovery records
-----------------------------------
- An `m4_plan` event in `events_recovery.jsonl`, written before any rerun: the full taint (posts,
  writes, sends, rerun and kept invocations, irreversible list), the undo conflicts, `taint_ms` and
  `tree_hash_after_repair` (the world's file hash once repaired; outbox excluded) and
  `tree_hash_expected` (what a correct repair leaves: run-start files with faulty inputs clean, plus
  the writes the taint did not mark).
- Manifest fields: `granularity`, `rerun_roles`, `kept`, `kept_complete` (tainted agents the
  completeness rule kept, "window" only), `irreversible`, `undo_conflicts`,
  `taint_ms`, `tree_hash_after_repair`, plus the fields every recovery writes (`mode`, `status`,
  `recovered_from`, `recovery_wall_ms`, `rerun_roles`, `repair_ms` (board and world steps),
  `recovery_log_overhead_ns` (time spent writing the recovery log)).
"""
from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from mccr import domain
from mccr.board import Board
from mccr.faults import CELLS_BY_NAME
from mccr.llm import LLMClient
from mccr.logging import EventLog, read_events
from mccr.orchestrator import RunConfig, run_crew, run_task, write_manifest, write_oracle
from mccr.provenance import Granularity, Taint, build_dag, retrieval_closure, taint_closure
from mccr.schema import AgentCtx
from mccr.tools import Policy, ToolRunner
from mccr.world import SnapshotRef, World, hash_manifest, sha256

BoardStep = Literal["keep", "wipe", "tombstone_tainted"]
WorldStep = Literal["keep", "restore_snapshot", "undo_tainted"]
RerunStep = Literal["all", "tainted", "tainted_rc"]


@dataclass(frozen=True)
class RecoveryMode:
    """One recovery mode: a choice for each pipeline step. See the module docstring."""
    name: str
    board: BoardStep
    world: WorldStep
    rerun: RerunStep
    granularity: Granularity | None = None
    summary: str = ""

    @property
    def uses_taint(self) -> bool:
        return ("tombstone_tainted" == self.board or "undo_tainted" == self.world
                or self.rerun in ("tainted", "tainted_rc"))

    def __post_init__(self):
        if self.uses_taint and self.granularity not in ("run", "window"):
            raise ValueError(f"{self.name}: a taint-based mode needs granularity 'run' or 'window'")
        if not self.uses_taint and self.granularity is not None:
            raise ValueError(f"{self.name}: granularity is only for taint-based modes")


MODES: dict[str, RecoveryMode] = {m.name: m for m in (
    # Phase 1 baselines.
    RecoveryMode("M1", board="keep", world="keep", rerun="all",
                 summary="Rerun every agent; the board and files stay as the fault left them"),
    RecoveryMode("M2", board="wipe", world="restore_snapshot", rerun="all",
                 summary="Wipe the board, restore the run-start files and clean inputs, rerun everyone"),
    # Phase 2 selective recovery (plan.md Part 2).
    RecoveryMode("M4", board="tombstone_tainted", world="undo_tainted", rerun="tainted",
                 granularity="run",
                 summary="Undo only what F reached (L-run) and rerun only those agents"),
    RecoveryMode("M4-window", board="tombstone_tainted", world="undo_tainted", rerun="tainted",
                 granularity="window",
                 summary="M4 with L-window: outputs before an agent's first tainted read stay live"),
    RecoveryMode("M4-rc", board="tombstone_tainted", world="undo_tainted", rerun="tainted_rc",
                 granularity="window",
                 summary="M4-window plus retrieval-closure: agents whose replayed searches change rerun too, "
                         "including readers of an omitted post once it is rewritten (K3)"),
    # Ablations: switch off the world step to show what fixing the files buys.
    RecoveryMode("M4-noworld", board="tombstone_tainted", world="keep", rerun="tainted",
                 granularity="run",
                 summary="M4 without undoing writes or replacing faulty inputs"),
    RecoveryMode("M2-boardonly", board="wipe", world="keep", rerun="all",
                 summary="M2 without restoring files: wipe the board and rerun everyone"),
)}

FRESH_RUN_MODES = ("M3",)


def _copy_run(faulted_run: Path, mode: str) -> Path:
    target = faulted_run.parent / f"{faulted_run.name}__recovered_{mode}"
    if target.exists():
        raise FileExistsError(f"{target} exists; runs are never overwritten (I6)")
    shutil.copytree(faulted_run, target)
    return target


def _run_start_snapshot(events: list[dict], store: Path) -> SnapshotRef:
    e = next(e for e in events if e["type"] == "world_snapshot")
    return SnapshotRef(e["snapshot_id"], store / "snapshots" / e["snapshot_id"], e["tree_hash"],
                       e["manifest"])


def _faulty_paths(F: set[str]) -> list[str]:
    return sorted({ref.removeprefix("file:").split("@")[0] for ref in F if ref.startswith("file:")})


def _replace_faulty_inputs(world: World, task_dir: Path, F: set[str]) -> None:
    """Put back the task's clean version of each file in F, byte for byte. A file the fault added
    (it has no clean version: no shipped fault does this yet; see the test) is deleted."""
    for rel in _faulty_paths(F):
        clean = task_dir / "world" / rel
        if clean.exists():
            world.write(rel, clean.read_text(), flag="fault_cleanup")
        elif (world.root / rel).exists():
            world._apply(world.normalize(rel), None, ctx=None, flag="fault_cleanup")


def _expected_tree_hash(events: list[dict], task_dir: Path, F: set[str], taint: Taint) -> str:
    """The world a correct repair leaves, before any rerun: the run-start files with each faulty input
    back to its clean version, plus every logged write the taint did not mark (kept agents' outputs).
    In aircraft every writer (A4, A5) is tainted, so this equals the clean task world; in other domains
    a file-writing agent can be kept, and its outputs belong in the repaired world."""
    files = dict(next(e for e in events if e["type"] == "world_snapshot")["manifest"])
    for rel in _faulty_paths(F):
        clean = task_dir / "world" / rel
        if clean.exists():
            files[rel] = sha256(clean.read_bytes())
        else:
            files.pop(rel, None)
    bad = set(taint.writes)
    for e in events:
        if e["type"] == "file_write" and e.get("phase", "main") == "main" and e["event_id"] not in bad:
            if e["post_hash"] is None:
                files.pop(e["path"], None)
            else:
                files[e["path"]] = e["post_hash"]
    return hash_manifest(files)


# Pipeline steps. Each takes the mode and implements one of its options.

def _repair_board(spec: RecoveryMode, board: Board, taint: Taint | None) -> None:
    live = {p.post_id for p in board.dump() if p.status == "live"}
    if spec.board == "wipe":
        board.tombstone(live, reason=f"{spec.name} wipe")
    elif spec.board == "tombstone_tainted":
        tainted = live & set(taint.posts)
        if tainted:
            board.tombstone(tainted, reason=f"{spec.name} taint")


def _repair_world(spec: RecoveryMode, world: World, events: list[dict], store: Path, task_dir: Path,
                  F: set[str], taint: Taint | None) -> list[str]:
    """Returns undo leftovers (`conflict:<path>` or `unknown:<event>`): writes not undone."""
    leftovers: list[str] = []
    if spec.world == "restore_snapshot":
        world.restore(_run_start_snapshot(events, store))
    elif spec.world == "undo_tainted":
        leftovers = world.undo_writes(taint.writes)
    if spec.world != "keep":
        _replace_faulty_inputs(world, task_dir, F)
    return leftovers


def _roles_to_rerun(spec: RecoveryMode, taint: Taint | None) -> tuple[str, ...]:
    return domain.active().roles if spec.rerun == "all" else tuple(taint.rerun_roles)


def _rerun_with_rc(task_spec: str, llm: LLMClient, tools: ToolRunner, config: RunConfig, seed: int,
                   events: list[dict], taint: Taint, board: Board, world: World, log: EventLog):
    """Rerun step "tainted_rc": walk the crew in order. A role in the taint reruns. Before a kept role
    is skipped, each of its logged searches (before its taint starts, if the completeness rule kept it)
    is replayed on the board as it is now: the original posts that existed before that search and are
    still live, plus every post the reruns so far have written. If a result set differs, the role's
    outputs from that search on are hidden or undone and it reruns too. This is how an omitted post,
    rewritten by its omitter's rerun, reaches the agents that would have found it (the omission rule,
    PHASE2_PLAN.md v5 section 3). Each check is logged as an `rc_check` event.

    Returns (statuses, roles added here, roles rerun in order, undo leftovers)."""
    from mccr.board import rank_posts
    main = [e for e in events if e.get("phase", "main") == "main"]
    position = {e["event_id"]: i for i, e in enumerate(main)}
    added_at = {e["post_id"]: i for i, e in enumerate(main) if e["type"] == "board_add"}
    nodes = {n.invocation: n for n in build_dag(main).crew()}
    rerun = set(taint.rerun_roles)
    statuses, dynamic, ran, leftovers = {}, [], [], []
    for role in domain.active().roles:
        inv = f"inv_{role}_0"
        node = nodes.get(inv)
        if role not in rerun and node is not None:
            stop = taint.starts.get(inv, len(node.events))
            for k, e in enumerate(node.events[:stop]):
                if e["type"] != "board_search":
                    continue
                i = position[e["event_id"]]
                view = [p for p in board.dump() if p.status == "live"
                        and (p.post_id not in added_at or added_at[p.post_id] < i)]
                replayed = [p.post_id for _, p in rank_posts(view, e["query"])[:e["k"]]]
                changed = set(replayed) != set(e["returned_post_ids"])
                log.emit("rc_check", AgentCtx(role, inv, None), searched_event=e["event_id"], query=e["query"],
                         logged=list(e["returned_post_ids"]), replayed=replayed, changed=changed)
                if changed:
                    later = node.events[k:]
                    posts = {x["post_id"] for x in later if x["type"] == "board_add"}
                    live = {p.post_id for p in board.dump() if p.status == "live"}
                    if posts & live:
                        board.tombstone(posts & live, reason="M4-rc retrieval-closure")
                    leftovers += world.undo_writes([x["event_id"] for x in later if x["type"] == "file_write"])
                    dynamic.append(role)
                    rerun.add(role)
                    break
        if role in rerun:
            statuses.update(run_crew(task_spec, llm, tools, config, attempt=1, seed=seed, roles=(role,)))
            ran.append(role)
    return statuses, dynamic, ran, leftovers


def recover(mode: str, faulted_run: Path, F: set[str], *, llm: LLMClient, tasks_root: Path,
            config: RunConfig = RunConfig()) -> Path:
    """Recover a finished faulted run with `mode`; returns the new run directory."""
    faulted_run = Path(faulted_run)
    manifest = json.loads((faulted_run / "manifest.json").read_text())
    domain.set_active(domain.of_manifest(manifest))   # a run is always recovered in its own domain
    task_dir = Path(tasks_root) / manifest["task_id"]

    if mode in FRESH_RUN_MODES:
        cell = CELLS_BY_NAME[manifest["fault_cell"]] if manifest["fault_cell"] != "clean" else None
        return run_task(task_dir, faulted_run.parent, llm, mode=mode, cell=cell, rep=manifest["rep"],
                        config=config)
    if mode not in MODES:
        raise ValueError(f"unknown recovery mode {mode!r}; known: {[*MODES, *FRESH_RUN_MODES]}")
    spec = MODES[mode]

    run_dir = _copy_run(faulted_run, mode)
    events = read_events(run_dir / "events.jsonl")
    log = EventLog(run_dir / "events_recovery.jsonl", f"{run_dir.name}", "recovery")
    store = run_dir / "world_store"
    world = World(run_dir / "world", log, store=store)
    world.index_writes(events)
    board = Board.from_events(events)
    board.log = log
    start = time.perf_counter()

    taint, rc, plan = None, None, {}
    if spec.uses_taint:
        t0 = time.perf_counter()
        if spec.rerun == "tainted_rc":
            rc = retrieval_closure(events, F, spec.granularity)
            taint = rc.taint
        else:
            taint = taint_closure(events, F, spec.granularity)
        plan["taint_ms"] = (time.perf_counter() - t0) * 1000
        if rc is not None:
            plan.update(rc_static_added=[i.split("_")[1] for i in rc.added], rc_changed=rc.changed)

    t0 = time.perf_counter()
    _repair_board(spec, board, taint)
    leftovers = _repair_world(spec, world, events, store, task_dir, F, taint)
    repair_ms = (time.perf_counter() - t0) * 1000
    roles = _roles_to_rerun(spec, taint)

    if taint is not None:
        plan.update(granularity=spec.granularity, rerun_roles=list(roles), kept=taint.kept,
                    kept_complete=taint.kept_complete,
                    irreversible=taint.irreversible, undo_conflicts=leftovers,
                    tree_hash_after_repair=world.tree_hash(),
                    tree_hash_expected=_expected_tree_hash(events, task_dir, F, taint))
        taint_fields = {k: v for k, v in taint.to_dict().items() if k not in plan}
        log.emit("m4_plan", mode=mode, **taint_fields, **plan)

    tools = ToolRunner(world, board, Policy(config.policy_mode), log)
    tools.default_k = config.bm25_k
    task_spec = (task_dir / "task_spec.md").read_text()
    if spec.rerun == "tainted_rc":
        statuses, dynamic, roles, more_leftovers = _rerun_with_rc(
            task_spec, llm, tools, config, manifest["rep"], events, taint, board, world, log)
        plan.update(rerun_roles=list(roles), rc_dynamic_added=dynamic,
                    rc_added=len(plan["rc_static_added"]) + len(dynamic),
                    undo_conflicts=plan["undo_conflicts"] + more_leftovers)
    else:
        statuses = run_crew(task_spec, llm, tools, config, attempt=1, seed=manifest["rep"], roles=roles)
    wall_ms = (time.perf_counter() - start) * 1000
    status = "ok" if all(s == "finished" for s in statuses.values()) else "degraded"
    log.emit("run_end", status=status, wall_ms=wall_ms, statuses=statuses)
    write_manifest(run_dir, run_id=run_dir.name, mode=mode, status=status,
                   recovered_from=faulted_run.name, recovery_wall_ms=wall_ms,
                   **{"rerun_roles": list(roles), "repair_ms": repair_ms,
                      "recovery_log_overhead_ns": log.overhead_ns, **plan})
    write_oracle(run_dir, task_dir)
    return run_dir
