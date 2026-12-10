"""Offline checks of M4 on the real Phase 1 runs (plan.md Part 2). No API calls.

For every faulted M0 run in --runs:
1. L-run taint's rerun roles must equal Phase 1's any-read metric (`metrics._tainted_agents`).
2. Counts the rerun roles per cell, where L-window keeps posts that L-run does not, and which agents
   the completeness rule keeps under L-window (plan.md Part 2b).
3. Applies M4's world repair (undo tainted writes newest first, replace faulty inputs) to a temporary
   copy of the run, and checks the files return to the clean run's start hash for that task.
4. Times the taint closure.
5. Retrieval-closure (K3): replays every logged search of every run in --runs on its original board
   (fidelity: must reproduce the log exactly), and counts the agents static retrieval-closure adds per
   cell under L-window. Omissions are caught during recovery, so they are not counted here.

`runs/` is only read; the repair works on copies in a temporary directory.

    PYTHONPATH=src python scripts/check_m4_offline.py --runs runs/main --out results/phase2/dataset_checks/m4_offline.json
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))   # runs without PYTHONPATH, like the other scripts

from mccr.logging import EventLog, read_events  # noqa: E402
from mccr.metrics import _reached, _tainted_agents  # noqa: E402
from mccr.provenance import replay_fidelity, retrieval_closure, taint_closure  # noqa: E402
from mccr.recovery import _replace_faulty_inputs  # noqa: E402
from mccr.world import World  # noqa: E402


def start_hash(run_dir: Path) -> str:
    return next(e for e in read_events(run_dir / "events.jsonl") if e["type"] == "world_snapshot")["tree_hash"]


def repaired_hash(run_dir: Path, events: list[dict], writes: list[str], task_dir: Path, F: list[str]):
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / run_dir.name
        shutil.copytree(run_dir, copy)
        world = World(copy / "world", EventLog(copy / "check.jsonl", "check", "recovery"),
                      store=copy / "world_store")
        world.index_writes(events)
        leftovers = world.undo_writes(writes)
        _replace_faulty_inputs(world, task_dir, set(F))
        return world.tree_hash(), leftovers


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, default=ROOT / "runs/main")
    parser.add_argument("--tasks", type=Path, default=ROOT / "tasks")
    parser.add_argument("--out", type=Path, help="optional JSON summary path")
    args = parser.parse_args()

    manifests = {d: json.loads((d / "manifest.json").read_text()) for d in sorted(args.runs.iterdir())
                 if (d / "manifest.json").exists() and "__recovered_" not in d.name}
    clean = defaultdict(set)
    for d, m in manifests.items():
        if m["mode"] == "M0" and m["fault_cell"] == "clean":
            clean[m["task_id"]].add(start_hash(d))
    faulted = [(d, m) for d, m in manifests.items() if m["mode"] == "M0" and m["fault_cell"] != "clean"]

    mismatches, not_clean, taint_ms = [], [], []
    roles = defaultdict(Counter)
    window_keeps_more, leftovers = Counter(), Counter()
    complete_kept = defaultdict(Counter)
    rc_added = defaultdict(Counter)
    searches, mismatches = 0, []
    for d in manifests:
        n, bad = replay_fidelity(read_events(d / "events.jsonl"))
        searches += n
        mismatches += [f"{d.name}:{b}" for b in bad]
    for d, m in faulted:
        events = read_events(d / "events.jsonl")
        t0 = time.perf_counter()
        run = taint_closure(events, m["F"], "run")
        taint_ms.append((time.perf_counter() - t0) * 1000)
        window = taint_closure(events, m["F"], "window")
        reached, _, _ = _reached(events, m["F"], None)
        phase1 = sorted(_tainted_agents(events, m["F"], reached))
        if run.rerun_roles != phase1:
            mismatches.append({"run": d.name, "L-run": run.rerun_roles, "phase1": phase1})
        roles[m["fault_cell"]][",".join(run.rerun_roles)] += 1
        if window.posts != run.posts:
            window_keeps_more[m["fault_cell"]] += 1
        complete_kept[m["fault_cell"]][",".join(i.split("_")[1] for i in window.kept_complete) or "none"] += 1
        rc = retrieval_closure(events, m["F"], "window")
        rc_added[m["fault_cell"]][",".join(i.split("_")[1] for i in rc.added) or "none"] += 1
        tree_hash, left = repaired_hash(d, events, run.writes, args.tasks / m["task_id"], m["F"])
        leftovers.update(x.split(":")[0] for x in left)
        if tree_hash not in clean[m["task_id"]]:
            not_clean.append({"run": d.name, "leftovers": left})

    taint_ms.sort()
    summary = {
        "faulted_runs": len(faulted),
        "lrun_vs_phase1_mismatches": mismatches,
        "rerun_roles_per_cell": {c: dict(v) for c, v in sorted(roles.items())},
        "window_keeps_more_posts_per_cell": dict(sorted(window_keeps_more.items())),
        "window_completeness_kept_per_cell": {c: dict(v) for c, v in sorted(complete_kept.items())},
        "replay_fidelity": {"searches": searches, "mismatches": mismatches},
        "rc_static_added_per_cell": {c: dict(v) for c, v in sorted(rc_added.items())},
        "files_clean_after_repair": len(faulted) - len(not_clean),
        "files_not_clean": not_clean,
        "undo_leftovers": dict(leftovers),
        "taint_ms_median": taint_ms[len(taint_ms) // 2] if taint_ms else None,
        "taint_ms_max": taint_ms[-1] if taint_ms else None,
    }
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
