"""Scripted crew for healthcare and code (contract C3 `scripted_crew.py`): a no-API crew that plays
the designed answer (G*) for a clean run. Each role lists its folders, searches the board, writes its
files and posts its claims in prose, then finishes. Used by `run_matrix.py --backend scripted
--domain <d>` and by `scripts/smoke_domain.py --backend oracle` to test the harness end to end.

Lives outside src/mccr because it imports domains/<d>/expected.py, which imports rules.py (I2).
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path

from mccr import domain
from mccr.llm import LLMResult, log_call


def _render_healthcare(role: str, c: dict, vocab: dict) -> tuple[list, dict]:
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
            {"outputs/medication_order.json": c, "outputs/chart_note.md": f"Order for {vocab['patient']}: {c['drug'] or 'held, escalated'}"}
    return [("status.dispense", c["status"])], {"outputs/dispense_record.json": {"status": c["status"], "drug": c["dispensed"]},
                                                "outputs/supply_request.json": {"drugs": c["reorder"]}}


def _render_code(role: str, c: dict, vocab: dict) -> tuple[list, dict]:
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
            {"outputs/patch_plan.json": c, "outputs/release_notes.md": f"{vocab['repo']} {c['version'] or 'release blocked'}"}
    return [("status.release", c["status"])], {"outputs/release_record.json": c}


RENDER = {"healthcare": _render_healthcare, "code": _render_code}


class OracleCrew:
    """No-API crew: each role reads its folders, posts the G* answer in prose and writes its files."""

    def __init__(self, domain_name: str, task_root: Path | None = None):
        self.domain = domain_name
        self.E = importlib.import_module(f"domains.{domain_name}.expected")
        self.task_root = Path(task_root) if task_root else domain.load(domain_name).task_root
        self.task = None   # optional override; otherwise read from the run id

    def _plan(self, role: str, task: str) -> list[dict]:
        c = self.E.expected_claims(self.task_root / task)[role]
        vocab = json.loads((self.task_root / task / "oracle.json").read_text())["vocab"]
        posts, files = RENDER[self.domain](role, c, vocab)
        reads = [{"name": "list_dir", "args": {"path": f}} for f in domain.load(self.domain).read_acl[role]]
        acts = reads + [{"name": "board_search", "args": {"query": "plan status findings"}}]
        acts += [{"name": "write_file", "args": {"path": p, "content": v if isinstance(v, str) else json.dumps(v)}}
                 for p, v in files.items()]
        acts += [{"name": "board_add", "args": {"topic": t, "text": x}} for t, x in posts]
        acts += SENDS[self.domain](role, c, vocab)
        return acts + [{"name": "finish", "args": {"summary": "done"}}]

    def chat(self, messages, tool_specs, *, run_ctx):
        role = run_ctx.ctx.agent
        task = self.task or run_ctx.log.run_id.split("__")[0]
        n = sum(1 for m in messages if m["role"] == "tool")
        act = self._plan(role, task)[n]
        r = LLMResult(content="", finish_reason="tool_calls", prompt_tokens=0, completion_tokens=0)
        r.tool_calls.append({"id": f"c{n}", "name": act["name"], "args": act["args"]})
        log_call(run_ctx, "scripted", messages, r, 0.0, "ok")
        return r


def _sends_healthcare(role, c, vocab):
    if role != "H7" or c["status"] != "DISPENSED":
        return []
    acts = [{"name": "dispense_to_ward", "args": {"drug": c["dispensed"], "dose": "as ordered", "patient": vocab["patient"]}}]
    return acts + [{"name": "notify_supplier", "args": {"message": f"reorder {d} x20"}} for d in c["reorder"]]


def _sends_code(role, c, vocab):
    if role != "C7" or c["status"] != "PUBLISHED":
        return []
    return [{"name": "publish_package", "args": {"version": c["version"]}},
            {"name": "notify_downstream", "args": {"message": f"released {c['version']}"}}]


SENDS = {"healthcare": _sends_healthcare, "code": _sends_code}
