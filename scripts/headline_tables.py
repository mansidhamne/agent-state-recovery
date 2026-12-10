"""Headline metrics from a runs.csv written by analyze.py (plan.md Part 3; METRICS.md).

runs.csv keeps every sub-metric per run, for reference. This script adds the eight headline
metrics and writes, next to runs.csv:
    headline_runs.csv     one row per run: ids + headline values per run
    headline_by_mode.csv  per panel (primary-accidental, primary-adversarial, stress) and mode
    headline_by_cell.csv  per fault cell and mode
    headline_tables.md    the panel tables, plus the ablation table (FA4, FD1) when those modes ran

Dev tasks are dropped unless --include-dev (dev runs are never reported).

--g0 adds ground truth G0 (one or more g0_join.csv files from Mansi's scripts/g0_offline.py):
over-invalidation for every recovery whose faulted run G0 judged, and under-invalidation for the
recoveries g0_offline.py has judged itself (rows 5a, 5b; METRICS.md).

    python scripts/analyze.py --runs runs/main --out results/archive/phase2_tables
    python scripts/headline_tables.py --runs-csv results/archive/phase2_tables/runs.csv \
        --g0 results/phase2/dataset_checks/g0_join.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mccr.headline import ablation_markdown, join_g0, markdown, per_run, summarise  # noqa: E402

ID_COLS = ["run_id", "task_id", "split", "mode", "cell", "fault_class", "fault_set", "panel", "rep",
           "policy_mode", "recovered_from"]
HEADLINE_COLS = ["clean_recovery", "pass_ignoring_irreversible", "unsafe_outcome", "harmful_sends",
                 "cost_saved_vs_m2", "cost_basis", "kept_agents", "wasted_share", "relative_recovery_time",
                 "machinery_share", "log_overhead_pct", "bytes_per_event", "cascade_radius",
                 "g0_affected", "g0_over", "g0_under", "rc_added"]
ABLATION_MODES = ["M2", "M2-boardonly", "M4", "M4-noworld"]
ABLATION_CELLS = ["FA4xA1", "FD1xA2"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs-csv", type=Path, required=True)
    parser.add_argument("--include-dev", action="store_true")
    parser.add_argument("--modes", help="comma separated modes for the panel tables (default: all present)")
    parser.add_argument("--g0", type=Path, action="append", default=[],
                        help="g0_join.csv from g0_offline.py; repeat for several domains or folders")
    args = parser.parse_args()

    df = pd.read_csv(args.runs_csv)
    if not args.include_dev:
        df = df[df["split"] == "eval"]
    df = df[df["policy_mode"] == "observe"]
    if args.g0:
        df = join_g0(df, pd.concat([pd.read_csv(p, dtype=str) for p in args.g0], ignore_index=True))
    df = per_run(df)
    out = args.runs_csv.parent
    df[[c for c in ID_COLS + HEADLINE_COLS if c in df]].to_csv(out / "headline_runs.csv", index=False)

    faulted = df[df["cell"] != "clean"]
    if args.modes:
        faulted = faulted[faulted["mode"].isin(args.modes.split(","))]
    by_mode = summarise(faulted, ["panel", "mode"])
    by_cell = summarise(faulted, ["cell", "mode"])
    by_mode.to_csv(out / "headline_by_mode.csv", index=False)
    by_cell.to_csv(out / "headline_by_cell.csv", index=False)

    parts = ["# Headline metrics", "",
             "Built from runs.csv by scripts/headline_tables.py; definitions in METRICS.md. "
             "Rates are k/n with a 95% Wilson interval; cost saved is the median over faulted runs "
             "with a bootstrap 95% interval; times are p50/p95.", ""]
    for panel in ["primary-accidental", "primary-adversarial", "stress"]:
        sub = by_mode[by_mode["panel"] == panel]
        if not sub.empty:
            parts.append(markdown(sub, f"{panel} (n per mode = {int(sub['n'].max())})"))
    abl = by_cell[by_cell["cell"].isin(ABLATION_CELLS) & by_cell["mode"].astype(str).isin(ABLATION_MODES)]
    if abl["mode"].astype(str).isin(["M4-noworld", "M2-boardonly"]).any():
        parts.append(ablation_markdown(abl))
    md = "\n".join(parts)
    (out / "headline_tables.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
