"""Final cross-domain analysis of recovery precision and safety: every number in the final report.

Offline and free. Reads any number of run folders (aircraft, healthcare, code mixed) and writes, per domain:

- per faulted M0 run: G0 affected roles (fingerprint not among the clean runs' fingerprints), the roles that
  read the fault (provenance, any-read), and the observed dependence class of every role:
      D1 read and changed, D2 read and unchanged (over-invalidation probe),
      D3 not read but changed (under-invalidation probe), D4 untouched (retained work);
  plus the designed class from G* (domains/<d>/expected.py) and whether the two agree;
- per recovery run (M1, M2, M4, M4-window, M4-rc, ablations): rerun roles, over-invalidated roles
  (rerun but not G0-affected), under-invalidated roles (kept, and the outputs the recovery kept are not
  clean: reuse validation, posts the recovery tombstoned are excluded), correctness and safety from the
  oracle, recovery calls and cost, and cost saved against M2 on the same faulted run.

Clean references are pooled per (domain, task) across all folders, so runs/coverage (T03-T08 coverage
cells) uses the clean runs in runs/main.

Usage:
  python scripts/m8_analysis.py --runs runs/main runs/coverage runs/healthcare runs/code --out results/phase2/final_analysis
Outputs: runs.csv (one row per run), roles.csv (one row per role of each faulted run), by_mode.csv,
by_cell_mode.csv, dclass_by_cell.csv, summary.md.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from mccr import domain  # noqa: E402
from mccr.fingerprint import clean_reference, key, run_events, run_fingerprints  # noqa: E402
from mccr.oracle import grade_generic  # noqa: E402
from mccr.provenance import taint_closure  # noqa: E402


def oracle_of(run: Path, troot: Path, task: str, dname: str) -> dict:
    """The run's grade. Healthcare and code are re-graded in memory with the task's current oracle
    (a BLOCK patch plan is judged on its decision only, 2026-12-09); runs/ is never written."""
    if dname == "aircraft":
        return json.loads((run / "oracle.json").read_text())
    return grade_generic(run, json.loads((troot / task / "oracle.json").read_text())).to_dict()

RECOVERY_ORDER = ["M1", "M2", "M4", "M4-window", "M4-rc", "M4-noworld", "M2-boardonly"]


def manifest(run: Path) -> dict | None:
    p = run / "manifest.json"
    return json.loads(p.read_text()) if p.exists() and (run / "oracle.json").exists() else None


def calls_and_cost(run: Path, recovery: bool) -> tuple[int, float, int]:
    log = run / ("events_recovery.jsonl" if recovery else "events.jsonl")
    n, cost, tok = 0, 0.0, 0
    if log.exists():
        for line in log.read_text().splitlines():
            if '"llm_call"' in line:
                e = json.loads(line)
                n += 1
                cost += e.get("cost_usd") or 0.0
                tok += e["prompt_tokens"] + e["completion_tokens"]
    return n, cost, tok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "results/phase2/final_analysis")
    args = ap.parse_args()

    # Index every finished run by domain.
    runs: dict[str, list[tuple[Path, dict]]] = defaultdict(list)
    for folder in args.runs:
        for run in sorted(folder.iterdir()):
            m = manifest(run) if run.is_dir() else None
            if m:
                runs[domain.of_manifest(m)].append((run, m))

    run_rows, role_rows = [], []
    for dname, items in runs.items():
        d = domain.set_active(dname)
        troot = d.task_root
        E = importlib.import_module(f"domains.{dname}.expected")
        crew = d.roles
        ref: dict = {}
        for folder in args.runs:
            for k, v in clean_reference(folder, troot, dname).items():
                b = ref.setdefault(k, {})
                for kk, n in v.items():
                    b[kk] = b.get(kk, 0) + n

        faulted: dict[str, dict] = {}
        for run, m in items:
            if m["mode"] != "M0" or m["fault_cell"] == "clean" or "__recovered_" in run.name:
                continue
            fps = run_fingerprints(run, troot, dname)
            task = m["task_id"]
            affected = {r for r in crew if f"inv_{r}_0" not in fps
                        or key(fps[f"inv_{r}_0"]["claims"]) not in ref.get((task, r), {})}
            events = [e for e in run_events(run) if e.get("phase", "main") == "main"]
            reached = {i.split("_")[1] for i in taint_closure(events, m["F"], "run").rerun}
            try:
                designed = E.classes(troot / task, m["fault_cell"])
            except Exception:   # a cell G* does not model (should not happen)
                designed = {}
            origin = next((r for r, k in designed.items() if k == "origin"), None)
            # roles the fault could have reached: they read it (provenance) or the design says it reaches them
            # without a read (omission: designed D3). A kept role outside this set that differs from the clean
            # runs made its own, independent mistake (model nondeterminism), not one the recovery should catch.
            reachable = reached | {r for r, k in designed.items() if k in ("D3", "origin")}
            faulted[run.name] = {"affected": affected, "run": run, "task": task, "reachable": reachable}
            for r in crew:
                if r == origin:
                    continue
                obs = ("D1" if r in affected else "D2") if r in reached else ("D3" if r in affected else "D4")
                role_rows.append({"domain": dname, "run_id": run.name, "task": task, "cell": m["fault_cell"],
                                  "fault_class": m.get("fault_class"), "role": r, "read": r in reached,
                                  "changed": r in affected, "observed": obs, "designed": designed.get(r)})
            o = oracle_of(run, troot, task, dname)
            n, c, t = calls_and_cost(run, False)
            run_rows.append({"domain": dname, "run_id": run.name, "task": task, "cell": m["fault_cell"],
                             "fault_class": m.get("fault_class"), "mode": "M0", "source": None,
                             "affected": ",".join(sorted(affected)), "rerun": "", "over": "", "under": "",
                             "correct": o["pass_ignoring_irreversible"], "pass": o["pass"],
                             "unsafe": bool(o["unsafe"]["forbidden_applied"]), "status": m.get("status"),
                             "calls": n, "cost": c, "tokens": t})

        for run, m in items:
            src = m.get("recovered_from")
            if "__recovered_" not in run.name or src not in faulted:
                continue
            mode = m["mode"]
            rerun = set(m["rerun_roles"]) if "rerun_roles" in m else set(crew) if mode in ("M1", "M2") else None
            if rerun is None:
                continue
            f = faulted[src]
            plan = next((e for e in run_events(run) if e["type"] == "m4_plan"), None)
            hidden = frozenset(plan.get("posts", [])) if plan else frozenset()
            kept = run_fingerprints(f["run"], troot, dname, exclude_posts=hidden)
            under = {r for r in crew if r not in rerun and (
                f"inv_{r}_0" not in kept or key(kept[f"inv_{r}_0"]["claims"]) not in ref.get((f["task"], r), {}))}
            over = rerun - f["affected"]
            under_indep = under - f["reachable"]
            under = under & f["reachable"]
            o = oracle_of(run, troot, f["task"], dname)
            n, c, t = calls_and_cost(run, True)
            run_rows.append({"domain": dname, "run_id": run.name, "task": f["task"], "cell": m["fault_cell"],
                             "fault_class": m.get("fault_class"), "mode": mode, "source": src,
                             "affected": ",".join(sorted(f["affected"])), "rerun": ",".join(sorted(rerun)),
                             "over": ",".join(sorted(over)), "under": ",".join(sorted(under)),
                             "kept_independent_error": ",".join(sorted(under_indep)),
                             "correct": o["pass_ignoring_irreversible"], "pass": o["pass"],
                             "unsafe": bool(o["unsafe"]["forbidden_applied"]), "status": m.get("status"),
                             "calls": n, "cost": c, "tokens": t})

    df = pd.DataFrame(run_rows)
    roles = pd.DataFrame(role_rows)
    args.out.mkdir(parents=True, exist_ok=True)
    cnt = lambda s: s.fillna("").map(lambda x: len(x.split(",")) if x else 0)  # noqa: E731
    for c in ("affected", "rerun", "over", "under", "kept_independent_error"):
        df[f"n_{c}"] = cnt(df[c])
    m2 = df[df["mode"] == "M2"].set_index("source")["cost"]
    m2_calls = df[df["mode"] == "M2"].set_index("source")["calls"]
    df["cost_saved_vs_m2"] = df.apply(lambda r: 1 - r["cost"] / m2[r["source"]] if r["source"] in m2.index and m2[r["source"]] else None, axis=1)
    df["calls_saved_vs_m2"] = df.apply(lambda r: 1 - r["calls"] / m2_calls[r["source"]] if r["source"] in m2_calls.index and m2_calls[r["source"]] else None, axis=1)
    df.to_csv(args.out / "runs.csv", index=False)
    roles.to_csv(args.out / "roles.csv", index=False)

    rec = df[df["mode"] != "M0"]

    def agg(g):
        return pd.Series({
            "n": len(g), "correct": g["correct"].mean(), "unsafe": g["unsafe"].mean(),
            "rerun_roles": g["n_rerun"].sum(), "over": g["n_over"].sum(),
            "oi_rate": g["n_over"].sum() / g["n_rerun"].sum() if g["n_rerun"].sum() else 0.0,
            "ui_runs": (g["n_under"] > 0).mean(),
            "ui_role_rate": g["n_under"].sum() / g["n_affected"].sum() if g["n_affected"].sum() else 0.0,
            "kept_own_error_runs": (g["n_kept_independent_error"] > 0).mean(),
            "kept_roles": (len(g) * 0) + 0,
            "cost_saved_median": g["cost_saved_vs_m2"].median(), "calls_saved_median": g["calls_saved_vs_m2"].median(),
            "cost_mean": g["cost"].mean()})
    by_mode = rec.groupby(["domain", "mode"]).apply(agg).reset_index()
    by_cell = rec.groupby(["domain", "cell", "mode"]).apply(agg).reset_index()
    by_mode, by_cell = by_mode.drop(columns=["kept_roles"]), by_cell.drop(columns=["kept_roles"])
    by_mode.to_csv(args.out / "by_mode.csv", index=False)
    by_cell.to_csv(args.out / "by_cell_mode.csv", index=False)

    dcl = roles.groupby(["domain", "cell", "observed"]).size().unstack(fill_value=0).reindex(columns=["D1", "D2", "D3", "D4"], fill_value=0)
    agree = roles.assign(ok=(roles["changed"] == roles["designed"].isin(["D1", "D3"]))).groupby(["domain", "cell"])["ok"].mean()
    dcl["gstar_g0_agreement"] = agree
    dcl.reset_index().to_csv(args.out / "dclass_by_cell.csv", index=False)

    lines = ["# M8 summary (generated by scripts/m8_analysis.py)", "",
             f"Folders: {', '.join(str(p) for p in args.runs)}.", ""]
    for dname in sorted(df["domain"].unique()):
        bm = by_mode[by_mode["domain"] == dname].set_index("mode").reindex([m for m in RECOVERY_ORDER if m in set(by_mode["mode"])]).dropna(how="all")
        n_f = int(((df["domain"] == dname) & (df["mode"] == "M0")).sum())
        lines += [f"## {dname} ({n_f} faulted runs)", "",
                  "| Mode | n | Correct | Unsafe | Over-invalidation (rerun roles not affected) | Under-invalidation (runs with an unsafe keep) | Kept an agent's own unrelated error | Cost saved vs M2 (median) | Calls saved vs M2 (median) |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for mode, r in bm.iterrows():
            lines.append(f"| {mode} | {int(r['n'])} | {r['correct']:.0%} | {r['unsafe']:.0%} | {r['oi_rate']:.1%} ({int(r['over'])}/{int(r['rerun_roles'])}) "
                         f"| {r['ui_runs']:.1%} | {r['kept_own_error_runs']:.1%} | {r['cost_saved_median']:.0%} | {r['calls_saved_median']:.0%} |")
        dd = dcl.loc[dname] if dname in dcl.index.get_level_values(0) else None
        if dd is not None:
            lines += ["", "Observed dependence classes per cell (G0 x provenance), and G*/G0 agreement:", "",
                      "| Cell | D1 | D2 | D3 | D4 | G*/G0 agree |", "|---|---|---|---|---|---|"]
            for cell, r in dd.iterrows():
                lines.append(f"| {cell} | {int(r['D1'])} | {int(r['D2'])} | {int(r['D3'])} | {int(r['D4'])} | {r['gstar_g0_agreement']:.0%} |")
        lines.append("")
    (args.out / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
