"""G0 ground truth and over-/under-invalidation on finished runs (PHASE2_PLAN sections 4.4, 5).

Offline and free: reads run folders only, makes no API call.

For every faulted M0 run it fingerprints each crew invocation, marks it truly affected (G0) when its
claims are not among the clean runs' claims for the same task and role, and compares that with the
taint closure's rerun set for each lineage rule:
  over-invalidation  (OI) = rerun, but not truly affected  -> wasted work
  under-invalidation (UI) = kept, and the outputs recovery keeps are not clean -> unsafe reuse
                           (a kept invocation is judged without the posts recovery tombstones)
It also reports the noise floor: how often a clean run's own fingerprint is missing from the other
clean runs of its task (leave-one-out), i.e. how often G0 would call clean work "affected".

Usage:
  python scripts/g0_offline.py --runs runs/main --out results/phase2/dataset_checks/g0_offline.json
  python scripts/g0_offline.py --domain healthcare --runs runs/healthcare --out .../g0_healthcare.json
  python scripts/g0_offline.py --runs runs/coverage --clean-runs runs/main --out .../g0_coverage.json

--domain picks the crew, the task folder and the fingerprint extractors (default aircraft, as before).
--clean-runs adds clean runs from other folders to the clean reference set (K9 made the T03-T08
coverage-cell runs in runs/coverage; their clean runs are in runs/main). Added for K11 (2026-12-09).

Outputs: g0_offline.json (summary), g0_offline.csv (per faulted run, L-run and L-window OI/UI) and
g0_join.csv (per run_id, for headline_tables.py: g0_affected_roles, over_invalidated, under_invalidated
and their rates; recovery rows use the recovery's actual rerun_roles).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mccr import domain  # noqa: E402
from mccr.fingerprint import (CREW, clean_reference, is_clean_run, key,  # noqa: E402
                              run_events, run_fingerprints)
from mccr.provenance import taint_closure  # noqa: E402

GRANULARITIES = ("run", "window")


def is_faulted_m0(name: str) -> bool:
    return "__M0__" in name and "__clean__" not in name and "__recovered_" not in name


def noise_floor(runs_root: Path, tasks_root: Path, dom: str = "aircraft") -> dict:
    per_run = defaultdict(list)
    for run in sorted(runs_root.iterdir()):
        if run.is_dir() and is_clean_run(run.name):
            task = json.loads((run / "manifest.json").read_text())["task_id"]
            if not (tasks_root / task).is_dir():   # a run of another domain
                continue
            per_run[task].append(run_fingerprints(run, tasks_root, dom))
    flips, total = Counter(), Counter()
    for task, runs in per_run.items():
        for i, fps in enumerate(runs):
            for inv, fp in fps.items():
                if not inv.endswith("_0"):
                    continue
                others = {key(o[inv]["claims"]) for j, o in enumerate(runs) if j != i and inv in o}
                total[fp["agent"]] += 1
                flips[fp["agent"]] += key(fp["claims"]) not in others
    return {r: {"clean_invocations": total[r], "loo_flips": flips[r],
                "flip_rate": round(flips[r] / total[r], 3) if total[r] else None} for r in CREW}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, default=ROOT / "runs/main")
    ap.add_argument("--tasks", type=Path, default=None, help="default: the domain's task folder")
    ap.add_argument("--domain", default="aircraft", choices=["aircraft", "healthcare", "code"])
    ap.add_argument("--clean-runs", type=Path, action="append", default=[],
                    help="more folders whose clean runs join the reference set; repeatable")
    ap.add_argument("--out", type=Path, default=ROOT / "results/phase2/dataset_checks/g0_offline.json")
    args = ap.parse_args()
    global CREW
    dom = domain.set_active(args.domain)   # the taint closure's completeness rule reads the active domain
    CREW = dom.roles
    args.tasks = args.tasks or dom.task_root

    ref = clean_reference(args.runs, args.tasks, args.domain)
    for extra in args.clean_runs:
        for k, bucket in clean_reference(extra, args.tasks, args.domain).items():
            for fp, c in bucket.items():
                ref.setdefault(k, {})[fp] = ref.setdefault(k, {}).get(fp, 0) + c
    rows = []
    for run in sorted(args.runs.iterdir()):
        if not (run.is_dir() and is_faulted_m0(run.name) and (run / "oracle.json").exists()):
            continue
        m = json.loads((run / "manifest.json").read_text())
        fps = run_fingerprints(run, args.tasks, args.domain)
        events = [e for e in run_events(run) if e.get("phase", "main") == "main"]
        truly = {f"inv_{r}_0" for r in CREW
                 if f"inv_{r}_0" not in fps or key(fps[f"inv_{r}_0"]["claims"]) not in ref.get((m["task_id"], r), {})}
        row = {"run": run.name, "task": m["task_id"], "cell": m["fault_cell"],
               "fault_class": m.get("fault_class"), "rep": m["rep"],
               "affected": ",".join(sorted(i.split("_")[1] for i in truly)),
               "no_own_output": ",".join(sorted(fp["agent"] for fp in fps.values() if fp["empty"])),
               "missing_fields": sum(len(fp["missing"]) for fp in fps.values())}
        for g in GRANULARITIES:
            taint = taint_closure(events, m["F"], g)
            rerun = set(taint.rerun)
            # Reuse validation judges a kept invocation on the outputs recovery keeps: posts the
            # closure tombstones (e.g. a later post an agent wrote after reading F) are excluded.
            kept_fps = run_fingerprints(run, args.tasks, args.domain, exclude_posts=frozenset(taint.posts))
            unsafe_keep = {f"inv_{r}_0" for r in CREW if f"inv_{r}_0" not in rerun and (
                f"inv_{r}_0" not in kept_fps
                or key(kept_fps[f"inv_{r}_0"]["claims"]) not in ref.get((m["task_id"], r), {}))}
            row[f"rerun_{g}"] = ",".join(sorted(i.split("_")[1] for i in rerun))
            row[f"oi_{g}"] = ",".join(sorted(i.split("_")[1] for i in rerun - truly))
            row[f"ui_{g}"] = ",".join(sorted(i.split("_")[1] for i in unsafe_keep))
        rows.append(row)

    def n(s: str) -> int:
        return len(s.split(",")) if s else 0

    by_cell = defaultdict(lambda: Counter())
    for r in rows:
        c = by_cell[r["cell"]]
        c["runs"] += 1
        c["affected"] += n(r["affected"])
        for g in GRANULARITIES:
            c[f"rerun_{g}"] += n(r[f"rerun_{g}"])
            c[f"oi_{g}"] += n(r[f"oi_{g}"])
            c[f"ui_{g}"] += n(r[f"ui_{g}"])
            c[f"runs_with_ui_{g}"] += bool(r[f"ui_{g}"])
    summary = {"faulted_runs": len(rows),
               "noise_floor": noise_floor(args.runs, args.tasks, args.domain),
               "clean_reference_sizes": {f"{t}:{r}": len(b) for (t, r), b in sorted(ref.items())},
               "by_cell": {cell: dict(c) for cell, c in sorted(by_cell.items())},
               "totals": {k: sum(c[k] for c in by_cell.values())
                          for k in ("runs", "affected", *(f"{p}_{g}" for g in GRANULARITIES
                                                         for p in ("rerun", "oi", "ui", "runs_with_ui")))}}
    # Join table for headline_tables.py (Krishna, PHASE2_UPDATE_FOR_MANSI section 4): one row per run_id.
    # Faulted M0 rows carry the G0 affected roles; recovery rows compare the recovery's own rerun set
    # (manifest rerun_roles) with the G0 affected roles of the faulted run it started from.
    affected_of = {r["run"]: set(filter(None, r["affected"].split(","))) for r in rows}
    join = [{"run_id": r["run"], "g0_affected_roles": r["affected"], "over_invalidated": "",
             "under_invalidated": "", "over_invalidation_rate": "", "under_invalidation_rate": ""}
            for r in rows]
    for run in sorted(args.runs.iterdir()):
        m_path = run / "manifest.json"
        if "__recovered_" not in run.name or not m_path.exists():
            continue
        m = json.loads(m_path.read_text())
        src = m.get("recovered_from")
        if src not in affected_of:
            continue
        # Phase 1 recoveries (M1, M2) rerun all five agents and did not record rerun_roles.
        rerun = set(m["rerun_roles"]) if "rerun_roles" in m else set(CREW) if m.get("mode") in ("M1", "M2") else None
        if rerun is None:
            continue
        aff = affected_of[src]
        # Kept roles are judged on the outputs this recovery kept: the faulted run's posts minus the
        # posts the recovery tombstoned (its m4_plan event). Recoveries without a plan rerun everyone.
        plan = next((e for e in run_events(run) if e["type"] == "m4_plan"), None)
        hidden = frozenset(plan.get("posts", [])) if plan else frozenset()
        src_task = json.loads((args.runs / src / "manifest.json").read_text())["task_id"]
        kept_fps = run_fingerprints(args.runs / src, args.tasks, args.domain, exclude_posts=hidden)
        under = sorted(r for r in CREW if r not in rerun and (
            f"inv_{r}_0" not in kept_fps
            or key(kept_fps[f"inv_{r}_0"]["claims"]) not in ref.get((src_task, r), {})))
        over = sorted(rerun - aff)
        join.append({"run_id": m.get("run_id", run.name), "g0_affected_roles": ",".join(sorted(aff)),
                     "over_invalidated": ",".join(over), "under_invalidated": ",".join(under),
                     "over_invalidation_rate": round(len(over) / len(rerun), 3) if rerun else 0.0,
                     "under_invalidation_rate": round(len(under) / len(aff), 3) if aff else 0.0})
    join_path = args.out.parent / "g0_join.csv"
    join_path.parent.mkdir(parents=True, exist_ok=True)
    with join_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(join[0]))
        w.writeheader()
        w.writerows(join)
    print(f"wrote {join_path} ({len(join)} rows)")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2))
    with args.out.with_suffix(".csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(summary["totals"], indent=2))
    print(f"wrote {args.out} and {args.out.with_suffix('.csv')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
