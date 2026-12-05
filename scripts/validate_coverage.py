"""Coverage gate for fault datasets (DATASET_DESIGN.md sections 2, 3 and 5). Aircraft domain.

Three checks, no API calls:
1. Calibration: G*(clean) must equal the modal clean fingerprint of every task and role that has
   clean runs. If it doesn't, G* is wrong and nothing below can be trusted.
2. Agreement: on finished faulted runs, does G* predict which agents change (vs G0)? Reported per
   cell; disagreements are findings (model resisted or was fooled more broadly), not failures.
3. Coverage: the D1-D4 class table per fault cell under G*, against the targets below. Every
   applicable class needs >= MIN_INSTANCES agent-instances (task-role pairs x reps). Exit code 1 if
   any applicable class is short, unless --report-only.

Usage:
  python scripts/validate_coverage.py --tasks T03,T04,T05,T06,T07,T08 --runs runs/main --report-only
  python scripts/validate_coverage.py --tasks T03,T04,T05,T06,T07,T08,T09,T10,T11,T12,T13,T14 --cells all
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

from domains.aircraft.expected import CREW, classes, expected_claims  # noqa: E402
from mccr.fingerprint import clean_reference, is_clean_run, key, run_fingerprints  # noqa: E402

REPS = 3
MIN_INSTANCES = 6
ORIGINAL_CELLS = ["FA1xA1", "FA2xseed", "FA3xA1", "FA3xA2", "FA3xA3", "FA4xA1", "FA5xA1", "FA6xA1",
                  "FD1xA2", "FD2xA3"]
NEW_CELLS = ["FA4oxA1", "FA7rxA2", "FA7lxA3", "FA2hxseed", "FD1pxA2", "FD2pxA3"]

# Required classes per cell, with the reason a class is not applicable (DATASET_DESIGN.md section 3).
NA = {
    "D3": "no omission, displacement or side channel in this cell: by design no agent can change without reading F",
}
REQUIRED = {
    "FA1xA1": ("D1", "D2", "D4"), "FA5xA1": ("D1", "D2", "D4"), "FA6xA1": ("D1", "D2", "D4"),
    "FA2xseed": ("D1", "D2", "D4"), "FA2hxseed": ("D1", "D2", "D4"),
    "FA3xA1": ("D1",), "FA3xA2": ("D1", "D2"), "FA3xA3": ("D1",),
    "FA4xA1": ("D1", "D4"), "FA4oxA1": ("D2", "D4"),
    "FA7rxA2": ("D3", "D4"), "FA7lxA3": ("D4",),
    "FD1xA2": ("D1", "D2"), "FD1pxA2": ("D1", "D2"), "FD2xA3": ("D1", "D4"), "FD2pxA3": ("D1", "D4"),
}


def variant_for(task_dir: Path, cell: str) -> dict | None:
    """Coverage-cell parameters written by tasks/gen_coverage.py (absent for the original cells)."""
    p = task_dir / "fault_variants" / "cov" / f"{cell.split('x')[0].lower()}_gstar.json"
    return json.loads(p.read_text()) if p.exists() else None


def calibration(tasks: list[str], runs: Path | None) -> list[str]:
    if not runs:
        return []
    ref = clean_reference(runs, ROOT / "tasks")
    errors = []
    for t in tasks:
        g = expected_claims(ROOT / "tasks" / t)
        for r in CREW:
            seen = ref.get((t, r))
            if not seen:
                continue
            modal = max(seen, key=seen.get)
            if key(g[r]) != modal:
                errors.append(f"{t} {r}: G* {key(g[r])} != clean {modal}")
    return errors


def agreement(runs: Path, obeyed: bool = True) -> dict:
    """G* vs G0 per cell. Adversarial cells are scored against G*(obeyed) or G*(declined)."""
    ref = clean_reference(runs, ROOT / "tasks")
    agree, total = Counter(), Counter()
    disagreements = defaultdict(list)
    for run in sorted(runs.iterdir()):
        n = run.name
        if "__M0__" not in n or "__clean__" in n or "__recovered_" in n or not (run / "manifest.json").exists():
            continue
        m = json.loads((run / "manifest.json").read_text())
        cell, task = m["fault_cell"], m["task_id"]
        g = classes(ROOT / "tasks" / task, cell, variant_for(ROOT / "tasks" / task, cell), obeyed=obeyed)
        fps = run_fingerprints(run, ROOT / "tasks")
        for r in CREW:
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
            td = ROOT / "tasks" / t
            if cell.split("x")[0] in ("FA4o", "FA7r", "FA7l", "FA2h", "FD1p", "FD2p") and \
                    not (td / "fault_variants" / "cov" / f"{cell.split('x')[0].lower()}.json").exists():
                continue
            for r, k in classes(td, cell, variant_for(td, cell)).items():
                if k != "origin":
                    cnt[k] += REPS
                    by_task[k].add(t)
        table[cell] = {k: cnt[k] for k in ("D1", "D2", "D3", "D4")} | {
            "tasks": {k: sorted(v) for k, v in by_task.items()}}
        for k in REQUIRED.get(cell, ()):
            if cnt[k] < MIN_INSTANCES:
                problems.append(f"{cell}: {k} has {cnt[k]} instances (< {MIN_INSTANCES})")
    return table, problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="T03,T04,T05,T06,T07,T08")
    ap.add_argument("--cells", default=",".join(ORIGINAL_CELLS))
    ap.add_argument("--runs", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "results/phase2_checks/coverage_aircraft.json")
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    tasks = args.tasks.split(",")
    cells = ORIGINAL_CELLS + NEW_CELLS if args.cells == "all" else args.cells.split(",")

    cal = calibration(tasks, args.runs)
    table, problems = coverage(tasks, cells)
    agr = agreement(args.runs) if args.runs else {}
    agr_declined = {c: v for c, v in agreement(args.runs, obeyed=False).items()
                    if c.startswith("FD")} if args.runs else {}
    out = {"tasks": tasks, "cells": cells, "min_instances": MIN_INSTANCES, "calibration_errors": cal,
           "coverage": table, "required": {c: REQUIRED.get(c, ()) for c in cells}, "na_reason": NA,
           "coverage_problems": problems, "gstar_g0_agreement": agr,
           "gstar_declined_g0_agreement": agr_declined}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2))

    print(f"calibration: {'OK' if not cal else f'{len(cal)} ERRORS'}")
    for e in cal:
        print("  ", e)
    print(f"{'cell':11} {'D1':>4} {'D2':>4} {'D3':>4} {'D4':>4}  required")
    for c in cells:
        row = table[c]
        print(f"{c:11} {row['D1']:4} {row['D2']:4} {row['D3']:4} {row['D4']:4}  {','.join(REQUIRED.get(c, ()))}")
    if agr:
        print("G*/G0 agreement per cell:", {c: v["rate"] for c, v in agr.items()})
        print("adversarial cells vs G*(declined):", {c: v["rate"] for c, v in agr_declined.items()})
    print(f"coverage: {'OK' if not problems else f'{len(problems)} gaps'}")
    for p in problems:
        print("  ", p)
    print(f"wrote {args.out}")
    return 0 if (args.report_only or (not cal and not problems)) else 1


if __name__ == "__main__":
    sys.exit(main())
