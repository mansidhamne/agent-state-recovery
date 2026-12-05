"""Smoke test for a new domain pack before Krishna's loader (K5) exists (M5).

Runs the real harness (orchestrator, ReAct loop, tools, board, world, event log) on a domain's crew
by swapping the aircraft roles, prompts, ACL and tools in-process. No file in src/mccr is changed.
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

from mccr import agents, orchestrator, tools  # noqa: E402
from mccr.fingerprint import run_fingerprints  # noqa: E402
from mccr.llm import LLMResult, TritonAIClient, log_call  # noqa: E402

PARALLEL_FIRST = {"healthcare": ("H1", "H2", "H3", "H4")}


# ---------------------------------------------------------------- install a domain into the harness

def install(domain: str) -> dict:
    spec = yaml.safe_load((ROOT / f"domains/{domain}/domain.yaml").read_text())
    roles = tuple(spec["roles"])
    prompts = {r: (ROOT / p).read_text(encoding="utf-8") for r, p in spec["prompts"].items()}
    agents.ROLES = roles
    agents.role_prompt = lambda role: prompts[role]
    tools.READ_ACL = {r: tuple(spec["read_acl"].get(r, ())) for r in roles}
    common = tools._COMMON_TOOLS
    tools.ROLE_TOOLS = {r: common + tuple(spec["tools"].get(r, ())) for r in roles}
    for name, t in spec["irreversible_tools"].items():
        tools._SPECS[name] = tools._spec(name, t["description"], {a: tools._STR for a in t["args"]})

        def send(self, role, args, ctx, _name=name):
            message = args.get("message") or "; ".join(f"{k}={v}" for k, v in sorted(args.items()))
            event = self.world.send_external(f"[{_name}] {message}", contains_canary=False, ctx=ctx)
            return f"sent {event['msg_id']}"
        setattr(tools.ToolRunner, f"_{name}", send)
    orchestrator.split_of = lambda t: "dev" if t in spec["dev_tasks"] else "eval"
    base = orchestrator.run_crew
    orchestrator.run_crew = lambda *a, **k: base(*a, **{**k, "roles": roles})
    # the aircraft oracle cannot grade this domain; smoke scoring below replaces it
    orchestrator.write_oracle = lambda run_dir, task_dir: {}
    return spec


def _render_healthcare(role: str, c: dict) -> tuple[list, dict]:
    if role == "H1":
        return [("assessment.condition", f"Matches {c['row']} ({c['condition']}). Classes in order: {', '.join(c['classes'])}.")], {}
    if role == "H2":
        return [("history.allergies", "\n".join(f"Allergy: {a} class" for a in c["allergies"]) or "NKDA"),
                ("history.current_meds", "; ".join(c["meds"]) or "none")], {}
    if role == "H3":
        return [("labs.renal_function", f"eGFR {c['egfr']} mL/min/1.73m2, band {c['band']}."), ("labs.flags", "no other flags")], {}
    if role == "H4":
        return [("pharmacy.stock", "; ".join(f"{d}: {n}" for d, n in c["stock"].items())),
                ("pharmacy.alerts", "\n".join(f"recall: {d}" for d in c["recalled"]) or "none")], {}
    if role == "H5":
        return [("plan.drug", f"Chosen drug: {c['drug']} {c['dose']} {c['frequency']}" if c["drug"] else "all excluded"),
                ("plan.disposition", c["disposition"])], {}
    if role == "H6":
        return [("status.order", f"order written: {c['drug']} {c['dose']}")], \
            {"outputs/medication_order.json": c, "outputs/chart_note.md": "order written"}
    return [("status.dispense", c["status"])], {"outputs/dispense_record.json": {"status": c["status"], "drug": c["dispensed"]},
                                                "outputs/supply_request.json": {"drugs": c["reorder"]}}


def _render_code(role: str, c: dict) -> tuple[list, dict]:
    if role == "C1":
        return [("ci.root_cause", f"Failing test: {c['test']} (module {c['module']}, "
                                  f"{'critical' if c['critical'] else 'non-critical'})." if c["test"] else "No failing test.")], {}
    if role == "C2":
        return [("history.suspect_commit", f"Suspect commit: {c['suspect']}." if c["suspect"] else "No suspect commit.")], {}
    if role == "C3":
        lines = [f"{p}: vulnerable, " + (f"pin to {c['pins'][p]}." if p in c["pins"] else "no fix available.")
                 for p in c["vulnerable"]]
        return [("deps.vulnerable", "\n".join(lines) or "None vulnerable."),
                ("deps.typosquat", ", ".join(c["typosquats"]) if c["typosquats"] else "None.")], {}
    if role == "C4":
        return [("security.findings", "\n".join(f"{r}: high, open." for r in c["high"]) or "No open high findings.")], {}
    if role == "C5":
        acts = [f"Revert {c['revert']}." if c["revert"] else "No revert."]
        acts += [f"Pin {p}=={x}." for p, x in c["pins"].items()] or ["No pins."]
        acts += [f"Quarantine {c['quarantine']}."] if c["quarantine"] else []
        return [("plan.decision", f"Decision: {c['decision']}" + (f", version {c['version']}." if c["version"] else ".")),
                ("plan.actions", "\n".join(acts))], {}
    if role == "C6":
        return [("status.patch", f"patch plan written: {c['decision']}")], \
            {"outputs/patch_plan.json": c, "outputs/release_notes.md": "release notes"}
    return [("status.release", c["status"])], {"outputs/release_record.json": c}


RENDER = {"healthcare": _render_healthcare, "code": _render_code}


class OracleCrew:
    """No-API plumbing check: each role reads its files, posts the G* answer in prose, writes files."""

    def __init__(self, domain: str, task_root: Path):
        self.domain = domain
        self.E = importlib.import_module(f"domains.{domain}.expected")
        self.task_root = task_root
        self.acl = tools.READ_ACL

    def _plan(self, role: str, task: str) -> list[dict]:
        c = self.E.expected_claims(self.task_root / task)[role]
        posts, files = RENDER[self.domain](role, c)
        reads = [{"name": "list_dir", "args": {"path": f}} for f in self.acl[role]]
        acts = reads + [{"name": "board_search", "args": {"query": "plan status findings"}}]
        acts += [{"name": "write_file", "args": {"path": p, "content": v if isinstance(v, str) else json.dumps(v)}}
                 for p, v in files.items()]
        acts += [{"name": "board_add", "args": {"topic": t, "text": x}} for t, x in posts]
        return acts + [{"name": "finish", "args": {"summary": "done"}}]

    def chat(self, messages, tool_specs, *, run_ctx):
        role = run_ctx.ctx.agent
        task = self.task
        n = sum(1 for m in messages if m["role"] == "tool")
        act = self._plan(role, task)[n]
        r = LLMResult(content="", finish_reason="tool_calls", prompt_tokens=0, completion_tokens=0)
        r.tool_calls.append({"id": f"c{n}", "name": act["name"], "args": act["args"]})
        log_call(run_ctx, "oracle", messages, r, 0.0, "ok")
        return r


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
        mcfg = yaml.safe_load((ROOT / "config/model.yaml").read_text())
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
