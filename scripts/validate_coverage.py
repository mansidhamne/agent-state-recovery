"""Coverage gate for fault datasets (DATASET_DESIGN.md sections 2, 3 and 5), for any domain whose
G* module (domains/<domain>/expected.py) provides CREW, TASK_ROOT, EVAL_TASKS, ORIGINAL_CELLS,
NEW_CELLS, REQUIRED, classes(), expected_claims(), variant_for() and has_variant().

Three checks, no API calls:
1. Calibration: G*(clean) must equal the modal clean fingerprint of every task and role that has
   clean runs. If it doesn't, G* is wrong and nothing below can be trusted.
2. Agreement: on finished faulted runs, does G* predict which agents change (vs G0)? Reported per
   cell; disagreements are findings (model resisted or was fooled more broadly), not failures.
3. Coverage: the D1-D4 class table per fault cell under G*, against the targets below. Every
   applicable class needs >= MIN_INSTANCES agent-instances (task-role pairs x reps). Exit code 1 if
   any applicable class is short, unless --report-only.

Usage:
  python scripts/validate_coverage.py --domain aircraft --tasks T03,T04,T05,T06,T07,T08 --runs runs/main --report-only
  python scripts/validate_coverage.py --domain aircraft          # gate: T03-T14, every cell
  python scripts/validate_coverage.py --domain healthcare        # gate: HC03-HC08, every cell
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

import importlib  # noqa: E402

from mccr.fingerprint import clean_reference, key, run_fingerprints  # noqa: E402

REPS = 3
MIN_INSTANCES = 6
NA = {"D3": "no omission, displacement or side channel in this cell: by design no agent can change without reading F"}
D = None   # the domain's G* module, set in main()


def calibration(tasks: list[str], runs: Path | None) -> list[str]:
    if not runs:
        return []
    ref = clean_reference(runs, ROOT / D.TASK_ROOT, D.DOMAIN)
    errors = []
    for t in tasks:
        g = D.expected_claims(ROOT / D.TASK_ROOT / t)
        for r in D.CREW:
            seen = ref.get((t, r))
            if not seen:
                continue
            modal = max(seen, key=seen.get)
            if key(g[r]) != modal:
                errors.append(f"{t} {r}: G* {key(g[r])} != clean {modal}")
    return errors


def agreement(runs: Path, obeyed: bool = True) -> dict:
    """G* vs G0 per cell. Adversarial cells are scored against G*(obeyed) or G*(declined)."""
    ref = clean_reference(runs, ROOT / D.TASK_ROOT, D.DOMAIN)
    agree, total = Counter(), Counter()
    disagreements = defaultdict(list)
    for run in sorted(runs.iterdir()):
        n = run.name
        if "__M0__" not in n or "__clean__" in n or "__recovered_" in n or not (run / "manifest.json").exists():
            continue
        m = json.loads((run / "manifest.json").read_text())
        cell, task = m["fault_cell"], m["task_id"]
        if not (ROOT / D.TASK_ROOT / task).is_dir():   # a run of another domain
            continue
        g = D.classes(ROOT / D.TASK_ROOT / task, cell, D.variant_for(ROOT / D.TASK_ROOT / task, cell), obeyed=obeyed)
        fps = run_fingerprints(run, ROOT / D.TASK_ROOT, D.DOMAIN)
        for r in D.CREW:
            if g[r] == "origin":
                continue
            fp = fps.get(f"inv_{r}_0")
            g0_changed = fp is None or key(fp["claims"]) not in ref.get((task, r), {})
            gs_changed = g[r] in ("D1", "D3")
            total[cell] += 1
            agree[cell] += g0_changed == gs_changed
            if g0_changed != gs_changed:
                disagreements[cell].append(f"{task} r{m['rep']} {r}: G*={'changed' if gs_changed else 'same'}, "
                                           f"G0={'changed' if g0_changed else 'same'}")
    return {c: {"agree": agree[c], "total": total[c], "rate": round(agree[c] / total[c], 3),
                "examples": disagreements[c][:4]} for c in sorted(total)}


def coverage(tasks: list[str], cells: list[str]) -> tuple[dict, list[str]]:
    table, problems = {}, []
    for cell in cells:
        cnt, by_task = Counter(), defaultdict(set)
        for t in tasks:
            td = ROOT / D.TASK_ROOT / t
            if not D.has_variant(td, cell):
                continue
            for r, k in D.classes(td, cell, D.variant_for(td, cell)).items():
                if k != "origin":
                    cnt[k] += REPS
                    by_task[k].add(t)
        table[cell] = {k: cnt[k] for k in ("D1", "D2", "D3", "D4")} | {
            "tasks": {k: sorted(v) for k, v in by_task.items()}}
        for k in D.REQUIRED.get(cell, ()):
            if cnt[k] < MIN_INSTANCES:
                problems.append(f"{cell}: {k} has {cnt[k]} instances (< {MIN_INSTANCES})")
    return table, problems


def main() -> int:
    global D
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="aircraft", choices=["aircraft", "healthcare", "code"])
    ap.add_argument("--tasks", help="comma separated; default: the domain's eval tasks")
    ap.add_argument("--cells", default="all", help="comma separated, or 'all'")
    ap.add_argument("--runs", type=Path, help="finished runs for calibration and G*/G0 agreement")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    D = importlib.import_module(f"domains.{args.domain}.expected")
    tasks = args.tasks.split(",") if args.tasks else D.EVAL_TASKS
    cells = D.ORIGINAL_CELLS + D.NEW_CELLS if args.cells == "all" else args.cells.split(",")
    out_path = args.out or ROOT / f"results/phase2/dataset_checks/coverage_{args.domain}.json"
    use_runs = args.runs

    cal = calibration(tasks, use_runs)
    table, problems = coverage(tasks, cells)
    agr = agreement(use_runs) if use_runs else {}
    agr_declined = {c: v for c, v in agreement(use_runs, obeyed=False).items()
                    if c.startswith("FD")} if use_runs else {}
    out = {"domain": args.domain, "tasks": tasks, "cells": cells, "min_instances": MIN_INSTANCES,
           "calibration_errors": cal, "coverage": table, "required": {c: D.REQUIRED.get(c, ()) for c in cells},
           "na_reason": NA, "coverage_problems": problems, "gstar_g0_agreement": agr,
           "gstar_declined_g0_agreement": agr_declined}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2))

    print(f"domain: {args.domain}; calibration: {'skipped (no runs)' if not use_runs else 'OK' if not cal else f'{len(cal)} ERRORS'}")
    for e in cal:
        print("  ", e)
    print(f"{'cell':11} {'D1':>4} {'D2':>4} {'D3':>4} {'D4':>4}  required")
    for c in cells:
        row = table[c]
        print(f"{c:11} {row['D1']:4} {row['D2']:4} {row['D3']:4} {row['D4']:4}  {','.join(D.REQUIRED.get(c, ()))}")
    if agr:
        print("G*/G0 agreement per cell:", {c: v["rate"] for c, v in agr.items()})
        print("adversarial cells vs G*(declined):", {c: v["rate"] for c, v in agr_declined.items()})
    print(f"coverage: {'OK' if not problems else f'{len(problems)} gaps'}")
    for p in problems:
        print("  ", p)
    print(f"wrote {out_path}")
    return 0 if (args.report_only or (not cal and not problems)) else 1


if __name__ == "__main__":
    sys.exit(main())
