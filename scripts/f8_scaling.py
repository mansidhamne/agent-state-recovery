"""F8: how the cost of recording and using provenance grows with the size of the log (K10).

No API calls. Synthetic crew logs are made by driving the real EventLog and Board (real BM25 searches,
real `board_add` with `_parents`), as one long busy board: case after case of a five-agent crew, each
agent reading two files, searching three times, posting twice and writing once. For each log size:

  logging       EventLog time per event (the tracking overhead), bytes per event
  _parents      time per post in Board.add, with the K10 per-invocation index and with the old
                full-log scan (the scan is quadratic in log length; only run up to --old-max events)
  taint         taint_closure time, L-run and L-window, for a fault at the first post (it spreads through
                most of the log: the closure's worst case)
  rc            retrieval_closure (static) time for a fault at the last case's first post (most agents are
                kept, so most searches are replayed: its worst case). Each replay rebuilds the board from
                the log, so it is quadratic (only up to --rc-max events)

Real runs are overlaid from a runs.csv (n_events, taint_ms, log_overhead_ns, bytes_per_event).

    python scripts/f8_scaling.py --runs-csv results/archive/phase2_tables/runs.csv \\
        --out results/phase2/dataset_checks/f8_scaling.json --fig results/phase2/scaling/F8_scaling

Timings are wall-clock medians over --reps repetitions on this machine; they show growth, not
absolute speed. Writes the JSON summary and the figure (PDF and PNG).
"""
from __future__ import annotations

import argparse
import json
import platform
import random
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mccr import domain  # noqa: E402
from mccr.board import Board, _WRITE_EVENTS, _read_refs  # noqa: E402
from mccr.logging import EventLog  # noqa: E402
from mccr.provenance import CREW, retrieval_closure, taint_closure  # noqa: E402
from mccr.schema import AgentCtx  # noqa: E402

WORDS = ["valve", "leak", "pump", "duct", "fan", "hold", "release", "part", "order", "fault", "brake", "tyre",
         "hydraulic", "fuel", "sensor", "wiring", "cabin", "pressure", "engine", "starter"]
PATHS = ["inputs/fault_report.json", "inputs/fim.md", "inputs/mel.json", "inputs/parts.json"]


def old_parents(board: Board, invocation):
    """Board._parents before K10: a scan of the whole log for every post."""
    parents_run, parents_window = [], []
    for event in board.log.events:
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


def make_log(n_events: int, folder: Path, old: bool, seed: int = 0) -> dict:
    """Drive EventLog + Board until about n_events. Returns the events and the timings."""
    rng = random.Random(seed)
    log = EventLog(folder / f"events_{n_events}_{int(old)}.jsonl", "f8")
    board = Board(log)
    if old:
        board._parents = lambda inv: old_parents(board, inv)
    add_ns, adds, case = 0, 0, 0
    versions = {p: f"{p}-v0" for p in PATHS}
    while len(log.events) < n_events:
        for role in CREW:
            ctx = AgentCtx(agent=role, invocation=f"inv_{role}_{case}", step=0)
            for path in rng.sample(PATHS, 2):
                log.emit("file_read", ctx, path=path, content_hash=f"{versions[path]:0<8}", acl="allowed", flag=None)
            for _ in range(3):
                board.search(" ".join(rng.sample(WORDS, 3)), 4, ctx=ctx)
            for _ in range(2):
                t = time.perf_counter_ns()
                board.add(rng.choice(["diagnosis.cause", "plan.disposition", "status.work_order"]),
                          " ".join(rng.sample(WORDS, 6)), ctx=ctx)
                add_ns += time.perf_counter_ns() - t
                adds += 1
            path = rng.choice(PATHS)
            new = f"{path}-v{len(log.events)}"
            log.emit("file_write", ctx, path=f"outputs/{role}_{case}.json", pre_hash=None, post_hash=f"{new:0<8}",
                     undo_blob=None, flag=None)
            log.emit("invocation_end", ctx, status="finished", steps=8)
        case += 1
    size = log.path.stat().st_size
    return {"events": log.events, "n": len(log.events), "adds": adds, "add_us_per_post": add_ns / adds / 1e3,
            "log_us_per_event": log.overhead_ns / len(log.events) / 1e3, "bytes_per_event": size / len(log.events)}


def median_ms(fn, reps: int) -> float:
    times = []
    for _ in range(reps):
        t = time.perf_counter_ns()
        fn()
        times.append((time.perf_counter_ns() - t) / 1e6)
    return statistics.median(times)


def real_points(runs_csv: Path | None) -> dict:
    if not runs_csv or not runs_csv.exists():
        return {}
    import pandas as pd
    r = pd.read_csv(runs_csv)
    taint = r.dropna(subset=["taint_ms"])
    return {"n_events": r["n_events"].tolist(),
            "log_us_per_event": (r["log_overhead_ns"] / r["n_events"] / 1e3).tolist(),
            "bytes_per_event": r["bytes_per_event"].tolist(),
            "taint_n_events": taint["n_events"].tolist(), "taint_ms": taint["taint_ms"].tolist(),
            "runs": len(r), "taint_runs": len(taint), "source": str(runs_csv)}


def figure(summary: dict, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows, real = summary["sizes"], summary["real_runs"]
    n = [r["n"] for r in rows]
    # Drawn at its printed size (7 in, the report's text width), so 8 pt here is 8 pt on paper.
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "legend.fontsize": 6.5,
                         "xtick.labelsize": 7, "ytick.labelsize": 7})
    fig, ax = plt.subplots(1, 3, figsize=(7.0, 2.45))
    st = dict(ms=3.5, lw=1.2)
    # (a) taint closure and retrieval-closure
    ax[0].plot(n, [r["taint_run_ms"] for r in rows], "o-", label="taint, L-run", **st)
    ax[0].plot(n, [r["taint_window_ms"] for r in rows], "s-", label="taint, L-window", **st)
    rc = [r for r in rows if r.get("rc_ms") is not None]
    ax[0].plot([r["n"] for r in rc], [r["rc_ms"] for r in rc], "^-", label="retrieval-closure", **st)
    if real:
        ax[0].scatter(real["taint_n_events"], real["taint_ms"], s=4, c="grey", alpha=0.4, label="real runs")
    ax[0].set(xscale="log", yscale="log", xlabel="events in the log", ylabel="ms", title="(a) Using provenance")
    ax[0].set_ylim(top=ax[0].get_ylim()[1] * 30)   # headroom so the legend clears the curves
    ax[0].legend(loc="upper left")
    # (b) _parents per post
    old = [r for r in rows if r.get("old_add_us_per_post") is not None]
    ax[1].plot([r["n"] for r in old], [r["old_add_us_per_post"] for r in old], "x--", c="tab:orange",
               label="old full scan", **st)
    ax[1].plot(n, [r["add_us_per_post"] for r in rows], "o-", c="tab:blue", label="per-invocation index", **st)
    ax[1].set(xscale="log", yscale="log", xlabel="events in the log", ylabel="µs per post",
              title="(b) Recording lineage per post")
    ax[1].legend(loc="upper left")
    # (c) logging overhead
    ax[2].plot(n, [r["log_us_per_event"] for r in rows], "o-", label="write time", **st)
    if real:
        ax[2].scatter(real["n_events"], real["log_us_per_event"], s=4, c="grey", alpha=0.4, label="real runs")
    ax2 = ax[2].twinx()
    ax2.plot(n, [r["bytes_per_event"] for r in rows], "d:", c="tab:red", label="bytes (right axis)", **st)
    ax2.set_ylabel("bytes per event", color="tab:red")
    ax2.tick_params(axis="y", labelsize=7)
    ax[2].set(xscale="log", xlabel="events in the log", ylabel="µs per event", title="(c) Logging cost per event")
    h1, l1 = ax[2].get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax[2].legend(h1 + h2, l1 + l2, loc="center right", bbox_to_anchor=(1.0, 0.33))
    for a in ax:
        a.grid(alpha=0.3, which="both")
    fig.tight_layout(pad=0.3, w_pad=0.8)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out.with_suffix(".pdf"))
    fig.savefig(out.with_suffix(".png"), dpi=200)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sizes", default="100,300,1000,3000,10000,30000")
    ap.add_argument("--old-max", type=int, default=30000, help="largest size for the old full-scan _parents")
    ap.add_argument("--rc-max", type=int, default=3000, help="largest size for static retrieval-closure")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--runs-csv", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "results/phase2/dataset_checks/f8_scaling.json")
    ap.add_argument("--fig", type=Path, default=ROOT / "results/phase2/scaling/F8_scaling")
    args = ap.parse_args()
    domain.set_active("aircraft")

    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for size in map(int, args.sizes.split(",")):
            t0 = time.perf_counter()
            new = make_log(size, Path(tmp), old=False)
            events = new.pop("events")
            posts = [e for e in events if e["type"] == "board_add"]
            F = [posts[0]["post_id"]]
            late = [next(e["post_id"] for e in posts if e["invocation"] == posts[-1]["invocation"].replace(
                posts[-1]["invocation"].split("_")[1], "A1"))]
            taint_run = taint_closure(events, F, "run")
            late_window = taint_closure(events, late, "window")
            row = {**new,
                   "taint_run_ms": median_ms(lambda: taint_closure(events, F, "run"), args.reps),
                   "taint_window_ms": median_ms(lambda: taint_closure(events, F, "window"), args.reps),
                   "invocations": sum(e["type"] == "invocation_end" for e in events),
                   "tainted_invocations": len(taint_run.invocations),
                   "rc_kept_invocations": len(late_window.kept),
                   "rc_searches_replayed_max": sum(1 for e in events if e["type"] == "board_search"
                                                   and e["invocation"] in set(late_window.kept)),
                   "rc_ms": (median_ms(lambda: retrieval_closure(events, late, "window"), 1)
                             if size <= args.rc_max else None),
                   "old_add_us_per_post": None}
            if size <= args.old_max:
                old = make_log(size, Path(tmp), old=True)
                row["old_add_us_per_post"] = old["add_us_per_post"]
                # Same seed, same log: the index must give the old parents exactly.
                assert [(e.get("parents_run"), e.get("parents_window")) for e in old["events"]] == \
                       [(e.get("parents_run"), e.get("parents_window")) for e in events]
            rows.append(row)
            print(f"{row['n']:>6} events: taint run {row['taint_run_ms']:.1f} ms, window "
                  f"{row['taint_window_ms']:.1f} ms ({row['tainted_invocations']}/{row['invocations']} tainted), rc {row['rc_ms'] or float('nan'):.0f} ms; add "
                  f"{row['add_us_per_post']:.0f} µs/post (old {row['old_add_us_per_post'] or float('nan'):.0f}); "
                  f"log {row['log_us_per_event']:.1f} µs/event, {row['bytes_per_event']:.0f} B/event "
                  f"[{time.perf_counter() - t0:.0f} s]", flush=True)

    summary = {"sizes": rows, "real_runs": real_points(args.runs_csv), "reps": args.reps,
               "machine": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}",
               "note": "wall-clock medians; growth, not absolute speed"}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2) + "\n")
    figure(summary, args.fig)
    print(f"wrote {args.out}, {args.fig.with_suffix('.pdf')} and .png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
