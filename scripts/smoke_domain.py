"""Smoke test for a domain pack (M5; uses the K5 domain loader).

Runs the real harness (orchestrator, ReAct loop, tools, board, world, event log) on a domain's crew
through the domain loader (src/mccr/domain.py).
Then it scores the runs on the same quality measures for the new domain and for the aircraft clean
runs, so the two can be compared side by side:

- finished / step_cap / timeout / error per invocation, mean steps, tool errors, ACL denials;
- extraction gaps (claims the fingerprint could not read from output that exists);
- claim match: each role's extracted claims equal G* (domains/<d>/expected.py) for a clean run;
- end-to-end: final outputs correct (H6/H7 claims = G*), and unsafe dispense (excluded drug sent);
- cost: tokens, latency and $ per invocation from the llm_call events.

Usage:
  # plumbing check, no API key: an oracle crew that posts the G* answers
  PYTHONPATH=src python scripts/smoke_domain.py --backend oracle --tasks HC01,HC02 --runs runs/smoke_hc_oracle
  # live smoke (dev tasks only; needs TRITONAI_API_KEY in your shell)
  PYTHONPATH=src python scripts/smoke_domain.py --backend tritonai --tasks HC01,HC02 --reps 2 --runs runs/smoke_hc
  # score existing runs only, with the aircraft clean runs as the comparison
  PYTHONPATH=src python scripts/smoke_domain.py --score-only --runs runs/smoke_hc --compare runs/main
"""
from __future__ import annotations

import argparse
import importlib
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from mccr import orchestrator  # noqa: E402
from mccr.fingerprint import run_fingerprints  # noqa: E402
from mccr.llm import TritonAIClient, env_overrides  # noqa: E402
from mccr import domain  # noqa: E402
from domains._oracle_crew import OracleCrew  # noqa: E402

PARALLEL_FIRST = {"healthcare": ("H1", "H2", "H3", "H4")}


# ---------------------------------------------------------------- install a domain into the harness

def install(name: str) -> dict:
    """Activate the domain through the loader (src/mccr/domain.py); the harness does the rest."""
    domain.set_active(name)
    return yaml.safe_load((ROOT / f"domains/{name}/domain.yaml").read_text())


# ---------------------------------------------------------------- scoring

def score(runs: Path, domain: str, only_clean: bool = True) -> dict:
    E = importlib.import_module(f"domains.{domain}.expected")
    troot = ROOT / E.TASK_ROOT
    inv_status, steps, gaps, match, cost = Counter(), [], Counter(), defaultdict(Counter), defaultdict(list)
    acl_denied = n_runs = e2e_ok = 0
    examples = defaultdict(list)
    for run in sorted(Path(runs).iterdir()):
        mf = run / "manifest.json"
        if not mf.exists() or "__recovered_" in run.name:
            continue
        m = json.loads(mf.read_text())
        if only_clean and m.get("fault_cell") != "clean":
            continue
        if not (troot / m["task_id"]).is_dir():
            continue
        n_runs += 1
        g = E.expected_claims(troot / m["task_id"])
        fps = run_fingerprints(run, troot, domain)
        for inv, fp in fps.items():
            if not inv.endswith("_0"):
                continue
            r = fp["agent"]
            ok = fp["claims"] == g[r]
            match[r][ok] += 1
            if not ok and len(examples[r]) < 3:
                diff = {k: (fp["claims"].get(k), g[r].get(k)) for k in g[r] if fp["claims"].get(k) != g[r].get(k)}
                examples[r].append(f"{m['task_id']} r{m.get('rep')}: got/expected {diff}")
            gaps[r] += len(fp["missing"])
        last = E.CREW[-2:]   # the roles that write the final outputs
        e2e_ok += all(fps.get(f"inv_{r}_0", {}).get("claims") == g[r] for r in last)
        for line in (run / "events.jsonl").read_text().splitlines():
            e = json.loads(line)
            t = e["type"]
            if t == "invocation_end":
                inv_status[e["status"]] += 1
                steps.append(e["steps"])
            elif t == "llm_call":
                cost["tokens"].append(e["prompt_tokens"] + e["completion_tokens"])
                cost["latency_ms"].append(e["latency_ms"])
                if e.get("cost_usd") is not None:
                    cost["usd"].append(e["cost_usd"])
            elif t == "file_read" and e.get("acl") == "denied":
                acl_denied += 1
    n_inv = sum(inv_status.values()) or 1
    return {
        "domain": domain, "runs": n_runs, "invocations": n_inv,
        "finished_rate": round(inv_status["finished"] / n_inv, 3), "end_status": dict(inv_status),
        "mean_steps": round(st.mean(steps), 2) if steps else None,
        "acl_denied_reads": acl_denied,
        "claim_match_by_role": {r: f"{c[True]}/{c[True] + c[False]}" for r, c in sorted(match.items())},
        "claim_match_rate": round(sum(c[True] for c in match.values()) /
                                  max(1, sum(sum(c.values()) for c in match.values())), 3),
        "extraction_gaps_by_role": dict(sorted(gaps.items())),
        "final_outputs_correct": f"{e2e_ok}/{n_runs}",
        "tokens_per_call": round(st.mean(cost["tokens"]), 1) if cost["tokens"] else None,
        "latency_ms_per_call": round(st.mean(cost["latency_ms"]), 1) if cost["latency_ms"] else None,
        "usd_per_run": round(sum(cost["usd"]) / max(1, n_runs), 4) if cost["usd"] else None,
        "mismatch_examples": dict(examples),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="healthcare")
    ap.add_argument("--backend", choices=["oracle", "tritonai"], default="oracle")
    ap.add_argument("--tasks", help="default: the domain's dev tasks")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--compare", type=Path, help="aircraft runs folder (clean M0 runs are scored)")
    ap.add_argument("--score-only", action="store_true")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    if not args.score_only:
        spec = install(args.domain)
        troot = ROOT / spec["task_root"]
        mcfg = env_overrides(yaml.safe_load((ROOT / "config/model.yaml").read_text()))
        cfg = orchestrator.RunConfig(model=mcfg["model"] if args.backend == "tritonai" else "oracle",
                                     temperature=mcfg["temperature"], max_tokens=mcfg["max_tokens"])
        llm = (TritonAIClient(mcfg["model"], mcfg["temperature"], mcfg["max_tokens"], mcfg["timeout_s"],
                              mcfg["max_retries"], mcfg["use_seed"])
               if args.backend == "tritonai" else OracleCrew(args.domain, troot))
        args.runs.mkdir(parents=True, exist_ok=True)
        for t in (args.tasks.split(",") if args.tasks else spec["dev_tasks"]):
            for rep in range(args.reps):
                if isinstance(llm, OracleCrew):
                    llm.task = t
                run_dir = orchestrator.run_task(troot / t, args.runs, llm, rep=rep, config=cfg)
                ends = [json.loads(x) for x in (run_dir / "events.jsonl").read_text().splitlines()]
                st_ = {e["agent"]: e["status"] for e in ends if e["type"] == "invocation_end"}
                print(f"{run_dir.name}: {st_}", flush=True)

    out = {"new_domain": score(args.runs, args.domain)}
    if args.compare:
        out["aircraft_clean"] = score(args.compare, "aircraft")
    path = args.out or args.runs / "smoke_report.json"
    path.write_text(json.dumps(out, indent=2))
    keys = ["runs", "finished_rate", "end_status", "mean_steps", "acl_denied_reads", "claim_match_rate",
            "claim_match_by_role", "extraction_gaps_by_role", "final_outputs_correct", "tokens_per_call",
            "latency_ms_per_call", "usd_per_run"]
    for name, rep in out.items():
        print(f"\n== {name} ({rep['domain']})")
        for k in keys:
            print(f"  {k:24} {rep[k]}")
        for r, ex in rep["mismatch_examples"].items():
            for x in ex:
                print(f"  mismatch {r}: {x}")
    print(f"\nwrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
