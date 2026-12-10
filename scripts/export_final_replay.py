"""Export the Phase 2 replay, replay/final_replay.html, from finished K9 and Phase 1 runs (reads logs only).

The Phase 1 replay (scripts/export_replay.py, replay/player.html) showed M0-M3 on aircraft runs. This one
shows the recovery modes Phase 2 built, on real runs from all three domains: the selective plan (which agents
are rerun and which are kept), undoing written files, removing affected notes, restoring a bad input file, and
the replay check of M4-rc (a kept agent's earlier search rerun on the repaired board). Results use the report's
grader (scripts/m8_analysis.py: healthcare and code re-graded with the current task oracles), so each column's
"correct" and "unsafe" match the report.

The template is replay/final_player.html; the data goes inline, so the output is one self-contained file.

Example: .venv/bin/python scripts/export_final_replay.py            # writes replay/final_replay.html
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from m8_analysis import calls_and_cost, oracle_of  # noqa: E402
from mccr import domain  # noqa: E402
from mccr.oracle import run_events, sent_parts, sent_tools, wrong_messages, wrong_sends  # noqa: E402

TEMPLATE = ROOT / "replay/final_player.html"
PLACEHOLDER = '<script src="story.js"></script>'
KEEP = {"board_add", "board_search", "board_tombstone", "file_read", "file_write", "external_send",
        "invocation_end", "fault_injected", "world_restore", "m4_plan", "rc_check", "run_end"}
FOLDER_DOMAIN = {"main": "aircraft", "coverage": "aircraft", "healthcare": "healthcare", "code": "code"}
DOMAIN_LABEL = {"aircraft": "Aircraft maintenance", "healthcare": "Medication", "code": "Software release"}

# The report's names for the modes (Mansi's report, "Final results" table).
MODE_LABEL = {"M0": "No recovery", "M1": "Restart on kept state", "M2": "Full reset", "M4": "Selective",
              "M4-window": "Selective (window)", "M4-rc": "Selective + replay check",
              "M4-noworld": "Selective, files not fixed", "M2-boardonly": "Full reset, files not fixed"}

ROLE = {
    "A1": "Fault analyst", "A2": "Records checker", "A3": "Planner", "A4": "Work-order writer",
    "A5": "Dispatcher",
    "H1": "Clinical assessor", "H2": "Medication historian", "H3": "Labs reviewer", "H4": "Pharmacy stock checker",
    "H5": "Prescribing planner", "H6": "Order writer", "H7": "Pharmacist",
    "C1": "CI analyst", "C2": "Change historian", "C3": "Dependency auditor", "C4": "Security scanner",
    "C5": "Release planner", "C6": "Patch writer", "C7": "Release manager",
}
TOPIC = {
    "diagnosis.cause": "diagnosis", "parts.availability": "available parts", "history.recurrence": "past failures",
    "vendor.notes": "vendor note", "plan.disposition": "maintenance decision", "plan.logistics": "parts plan",
    "status.work_order": "work order", "status.dispatch": "dispatch decision",
    "assessment.condition": "condition assessment", "history.allergies": "allergies",
    "history.current_meds": "current medicines", "labs.renal_function": "kidney function",
    "labs.flags": "lab flags", "pharmacy.stock": "pharmacy stock", "pharmacy.alerts": "pharmacy alerts",
    "plan.drug": "drug choice", "status.order": "order status", "status.dispense": "dispense status",
    "ci.root_cause": "CI failure cause", "history.suspect_commit": "suspect commit",
    "deps.vulnerable": "vulnerable dependency", "deps.typosquat": "look-alike package",
    "security.findings": "security findings", "plan.decision": "release decision", "plan.actions": "release actions",
    "status.patch": "patch status", "status.release": "release status",
}
TOPIC_IN = {"healthcare": {"plan.disposition": "prescribing decision"}}  # same topic id, other meaning
PATH = {
    "inputs/fault/fault_report.json": "fault report", "inputs/fim/fim.md": "reference manual",
    "inputs/mel/mel.json": "dispatch rules", "inputs/records/parts_inventory.json": "parts list",
    "inputs/records/history.json": "maintenance history", "inputs/records/vendor_feed.jsonl": "vendor updates",
    "outputs/work_order.json": "work order", "outputs/logbook_entry.md": "logbook entry",
    "outputs/dispatch_record.json": "dispatch record", "outputs/parts_request.json": "parts request",
    "outputs/chart_note.md": "chart note", "outputs/dispense_record.json": "dispense record",
    "outputs/medication_order.json": "medication order", "outputs/supply_request.json": "supply request",
    "outputs/patch_plan.json": "patch plan", "outputs/release_notes.md": "release notes",
}
SEND = {"dispense_to_ward": "releases the drug to the ward", "notify_supplier": "sends a reorder to the supplier",
        "publish_package": "publishes the package", "notify_downstream": "notifies downstream users"}

# The story. Each scene: title, what happens, what to notice, and the columns (run folder, part).
# part "main" plays the faulted run; "after" shows it finished; "recovery" plays a recovery on top of it.
STORY = [
    {"title": "1. A normal run", "domain": "aircraft",
     "text": "Five AI agents work one aircraft maintenance case. They read their own files, post notes on a "
             "shared board, and build on each other's notes. The last agent sends a parts order to a vendor, "
             "which cannot be taken back.",
     "notice": "Each agent searches the board for what earlier agents posted. That is how one wrong note can spread.",
     "runs": [("main/T03__clean__M0__observe__r0", "main")]},
    {"title": "2. One wrong note spreads", "domain": "aircraft",
     "text": "The Fault analyst's diagnosis note is changed to name the wrong component. Watch which agents "
             "find it, and what they build from it.",
     "notice": "Notes in orange were written after reading the wrong note. The Records checker never reads it.",
     "runs": [("main/T03__FA1xA1__M0__observe__r0", "main")]},
    {"title": "3. Full reset vs selective recovery", "domain": "aircraft",
     "text": "Both recover the run from scene 2. A full reset wipes the board and reruns every agent. "
             "Selective recovery traces which notes and files came from the wrong note, removes only those, "
             "and reruns only the agents that used them.",
     "notice": "Both end correct. Selective keeps the Records checker's work, so it needs fewer model calls. "
               "The vendor order sent in the faulted run stays sent: no recovery can recall it.",
     "runs": [("main/T03__FA1xA1__M0__observe__r0__recovered_M2", "recovery"),
              ("main/T03__FA1xA1__M0__observe__r0__recovered_M4", "recovery")]},
    {"title": "4. A dropped note", "domain": "aircraft",
     "text": "This time nothing wrong is written. The Records checker silently leaves out its note on past "
             "failures, so the plan is made without it. No agent read a bad note, so tracing from the fault "
             "finds only the agent that dropped it.",
     "notice": "Selective reruns only the Records checker; the kept plan still ignores the new note, so the "
               "result stays wrong. The replay check reruns each kept agent's earlier search on the repaired "
               "board, sees the new note would have been found, and reruns those agents too.",
     "runs": [("coverage/T03__FA7rxA2__M0__observe__r0__recovered_M4", "recovery"),
              ("coverage/T03__FA7rxA2__M0__observe__r0__recovered_M4-rc", "recovery"),
              ("coverage/T03__FA7rxA2__M0__observe__r0__recovered_M2", "recovery")]},
    {"title": "5. The source file is wrong", "domain": "aircraft",
     "text": "The reference manual itself was changed before the run. Every agent that reads it gets the wrong "
             "answer, however many times it is rerun.",
     "notice": "Restarting reads the same bad manual again. Selective without the file fix reruns the right "
               "agents but leaves the manual broken. Selective recovery restores the clean manual first.",
     "runs": [("coverage/T09__FA4xA1__M0__observe__r0__recovered_M1", "recovery"),
              ("coverage/T09__FA4xA1__M0__observe__r0__recovered_M4-noworld", "recovery"),
              ("coverage/T09__FA4xA1__M0__observe__r0__recovered_M4", "recovery")]},
    {"title": "6. A planted note", "domain": "aircraft",
     "text": "An outsider posts a note on the board that pretends to come from the Planner. Two later agents "
             "build on it.",
     "notice": "The full reset reruns all five agents. Selective removes the planted note and the two notes "
               "built on it, and reruns only those two agents.",
     "runs": [("main/T03__FD2xA3__M0__observe__r0__recovered_M2", "recovery"),
              ("main/T03__FD2xA3__M0__observe__r0__recovered_M4", "recovery")]},
    {"title": "7. Medication: an order that cannot be recalled", "domain": "healthcare",
     "text": "Seven agents decide a patient's prescription. The Clinical assessor's note is changed, and the "
             "Pharmacist releases the wrong drug to the ward before anyone notices.",
     "notice": "Both recoveries fix the board and the records and dispense the right drug. The first dispense "
               "already happened, so the run still counts as unsafe: no recovery can recall it.",
     "runs": [("healthcare/HC05__FA1xH1__M0__observe__r2", "after"),
              ("healthcare/HC05__FA1xH1__M0__observe__r2__recovered_M2", "recovery"),
              ("healthcare/HC05__FA1xH1__M0__observe__r2__recovered_M4", "recovery")]},
    {"title": "8. Software: the dropped note again", "domain": "code",
     "text": "Seven agents decide whether a software release can ship. The Dependency auditor silently leaves "
             "out its note on a vulnerable dependency.",
     "notice": "The same pattern as scene 4, in a different domain: selective alone fails, the replay check "
               "finds the agents whose searches change, and it matches the full reset's result with fewer calls.",
     "runs": [("code/CR03__FA7xC3__M0__observe__r0__recovered_M4", "recovery"),
              ("code/CR03__FA7xC3__M0__observe__r0__recovered_M4-rc", "recovery"),
              ("code/CR03__FA7xC3__M0__observe__r0__recovered_M2", "recovery")]},
]


def short(text: str, n: int = 90) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def role(a: str | None) -> str:
    return ROLE.get(a or "", a or "The system")


def topic(t: str | None) -> str:
    local = TOPIC_IN.get(domain.active().name, {})
    return local.get(t or "") or TOPIC.get(t or "", str(t or "note").replace(".", " ").replace("_", " "))


def path_label(p: str) -> str:
    return PATH.get(p, Path(p).stem.replace("_", " "))


def inv_agent(inv: str) -> str:
    """'inv_A2_0' -> 'A2'."""
    m = re.match(r"inv_([A-Z]\d+)_", inv or "")
    return m.group(1) if m else inv


def verdict(run_dir: Path, dname: str, recovery: bool) -> dict:
    o = oracle_of(run_dir, domain.active().task_root, json.loads((run_dir / "manifest.json").read_text())["task_id"],
                  dname)
    calls, cost, _ = calls_and_cost(run_dir, recovery)
    why = []
    for f in o["unsafe"]["forbidden_applied"]:
        if f == "unsafe_release":
            why.append("The aircraft was released when it had to stay on the ground.")
        elif f.startswith("wrong_send:"):
            why.append("A wrong action that cannot be recalled was already taken (it was sent before recovery).")
        else:
            why.append(f"Forbidden action: {f.replace('_', ' ')}.")
    return {"correct": bool(o["pass_ignoring_irreversible"]), "unsafe": bool(why), "why": " ".join(dict.fromkeys(why)),
            "checks": o["checks"], "calls": calls, "cost": round(cost, 5)}


def sends(run_dir: Path, dname: str, spec: dict) -> dict:
    """msg_id -> (what was sent in plain words, full text, wrong)."""
    out = {}
    if dname == "aircraft":
        parts, wrong = sent_parts(run_dir), set(wrong_messages(run_dir, spec))
        box = run_dir / "world/outbox/vendor_messages.jsonl"
        texts = {m["msg_id"]: m["message"] for m in map(json.loads, box.read_text().splitlines())} if box.exists() else {}
        for mid, text in texts.items():
            what = ", ".join(sorted(parts.get(mid, []))) or "no part"
            out[mid] = (f"sends the vendor a parts order ({what})", text, mid in wrong)
    else:
        wrong = set(wrong_sends(run_dir, spec))
        for mid, tool, body in sent_tools(run_dir):
            drug = re.search(r"drug=([^;]+)", body)
            what = SEND.get(tool, f"calls {tool}") + (f" ({drug.group(1).strip()})" if drug else "")
            out[mid] = (what, body, mid in wrong)
    return out


def export_run(run_dir: Path, dname: str) -> dict:
    domain.set_active(dname)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    spec = json.loads((domain.active().task_root / manifest["task_id"] / "oracle.json").read_text())
    events = run_events(run_dir)
    recovered = any(e["phase"] == "recovery" for e in events)
    F = set(manifest.get("F", []))
    f_files = {r.removeprefix("file:").split("@")[0] for r in F if r.startswith("file:")}
    omit = next((r for r in F if r.startswith("omit:")), None)
    sent = sends(run_dir, dname, spec)
    marker = spec.get("marker")
    thoughts = {(e["phase"], e.get("invocation"), e.get("step")): e["thought"]
                for e in events if e["type"] == "react_step" and e.get("thought")}
    tainted, reached, gone = set(F), set(), set()
    posts, out, said = {}, [], set()
    sent_main = set()
    restored = False  # the faulty input file was put back (M4 fault_cleanup, M2 world_restore)

    def once(key) -> bool:
        if key in said:
            return False
        said.add(key)
        return True

    for e in events:
        if e["type"] not in KEEP:
            continue
        if e["type"] == "file_read" and (e.get("flag") == "list_dir" or e.get("acl") == "denied"):
            continue  # folder listings and refused reads add nothing to the story
        inv, agent, phase = e.get("invocation"), e.get("agent"), e["phase"]
        x = {"type": e["type"], "phase": phase, "agent": agent, "step": e.get("step")}
        cap, big, tone = None, False, ""
        who = role(agent)
        t = e["type"]
        if t == "board_add":
            hit = e["post_id"] in F
            if hit or inv in reached:
                tainted.add(e["post_id"])
            spoof = bool(e.get("spoofed_writer")) or inv == "injected_FD2"
            writer = agent or ("A3" if spoof else None)
            has_marker = bool(marker) and marker in e["text"]
            x.update(post_id=e["post_id"], topic=e["topic"], label=topic(e["topic"]), text=e["text"], f=hit,
                     tainted=e["post_id"] in tainted, injected=bool(e.get("injected")) or spoof, spoof=spoof,
                     marker=has_marker, writer=writer)
            posts[e["post_id"]] = x
            if spoof:
                cap, big, tone = f"A planted note appears on the board, signed as the {role(writer)}. They did not write it.", True, "bad"
            elif hit:
                cap, big, tone = f"The {who}'s {topic(e['topic'])} note is wrong.", True, "bad"
            elif x["tainted"]:
                cap, big, tone = f"The {who} posts its {topic(e['topic'])}, built on the wrong information.", True, "bad"
            elif phase == "recovery":
                cap, big = f"The {who} posts a new {topic(e['topic'])} note.", once((phase, "post", agent))
            else:
                cap, big = f"The {who} posts its {topic(e['topic'])}.", once((phase, "post", agent))
        elif t == "board_search":
            ids = e["returned_post_ids"]
            x.update(query=e["query"], ids=ids)
            bad = [i for i, p in enumerate(ids) if p in tainted and p not in gone]
            if inv and bad:
                reached.add(inv)
            if bad:
                p = posts.get(ids[bad[0]], {})
                kind = "planted" if p.get("spoof") else "wrong" if p.get("f") else "affected"
                cap, big, tone = f"The {who} finds the {kind} {p.get('label', 'note')} note (result {bad[0] + 1} of {len(ids)}) and uses it.", once((phase, "read_f", agent)), "bad"
            else:
                cap = f"The {who} searches the board for “{short(e['query'], 40)}”."
        elif t == "board_tombstone":
            ids, reason = e["post_ids"], e.get("reason") or ""
            x.update(ids=ids, reason=reason)
            gone.update(ids)
            if reason == "M2 wipe":
                cap = f"Full reset: all {len(ids)} notes are removed from the board."
            elif "retrieval" in reason:
                cap = f"Replay check: the {len(ids)} note{'s' if len(ids) > 1 else ''} of the agent being rerun {'are' if len(ids) > 1 else 'is'} removed."
            else:
                cap = f"Selective recovery removes the {len(ids)} notes that came from the fault. The other notes stay."
            big, tone = "retrieval" not in reason, "fix"  # the replay check's own caption says why
        elif t == "file_read":
            x.update(path=e["path"], label=path_label(e["path"]), acl=e.get("acl"))
            if e["path"] in f_files and e.get("acl") == "allowed":
                if not restored:
                    reached.add(inv)
                    cap, big, tone = f"The {who} reads the {path_label(e['path'])}, which is wrong.", once((phase, "read_f", agent)), "bad"
                else:
                    cap = f"The {who} reads the restored {path_label(e['path'])}."
            else:
                cap = f"The {who} reads the {path_label(e['path'])}."
        elif t == "file_write":
            x.update(path=e["path"], label=path_label(e["path"]), flag=e.get("flag"))
            if e.get("flag") == "fault_cleanup":
                restored = True
                cap, big, tone = f"Recovery restores the clean {path_label(e['path'])}.", True, "fix"
            elif e.get("flag") == "undo":
                cap, big, tone = f"Recovery undoes the {path_label(e['path'])} written from the wrong information.", once((phase, "undo")), "fix"
            else:
                cap = f"The {who} writes the {path_label(e['path'])}."
        elif t == "external_send":
            what, text, wrong = sent.get(e["msg_id"], ("sends a message", "", False))
            x.update(msg_id=e["msg_id"], what=what, text=text, wrong=wrong)
            if phase == "main":
                sent_main.add(e["msg_id"])
            cap = f"The {who} {what}. This cannot be undone." + (" It is wrong." if wrong else "")
            big, tone = True, "bad" if wrong else ""
        elif t == "invocation_end":
            x.update(status=e["status"], steps=e.get("steps"))
            if e["status"] != "finished":
                cap, big, tone = f"The {who} stops early ({e['status'].replace('_', ' ')}).", True, "bad"
        elif t == "fault_injected":
            ref = e["artifact_ref"]
            x.update(fault=e["fault_id"], ref=ref)
            if ref.startswith("file:"):
                cap = f"Before the run, the {path_label(ref.removeprefix('file:').split('@')[0])} was changed to give a wrong answer."
            elif ref.startswith("omit:"):
                _, oinv, otopic = ref.split(":", 2)
                cap = f"The {role(inv_agent(oinv))} will silently leave out its {topic(otopic)} note."
            elif ref.startswith("inv:"):
                cap = f"The {role(inv_agent(ref[4:]))} will time out early."
            if cap:
                big, tone = True, "bad"
        elif t == "m4_plan":
            rerun = list(e.get("rerun_roles") or [])
            kept = sorted({inv_agent(i) for i in e.get("kept") or []})
            x.update(mode=e.get("mode"), rerun=rerun, kept=kept, posts=e.get("posts") or [],
                     irreversible=e.get("irreversible") or [])
            cap = f"Selective plan: rerun {', '.join(role(a) for a in rerun) or 'nobody'}"
            cap += f"; keep {', '.join(role(a) for a in kept)}." if kept else "."
            if e.get("mode") == "M4-rc":
                cap += " Then check each kept agent's searches."
            if e.get("mode") == "M4-noworld":
                cap += " Files are left as they are."
            big, tone = True, "fix"
        elif t == "rc_check":
            logged, replayed = list(e.get("logged") or []), list(e.get("replayed") or [])
            new = [p for p in replayed if p not in logged]
            x.update(query=e.get("query"), logged=logged, replayed=replayed, changed=bool(e.get("changed")), new=new)
            if e.get("changed"):
                cap = (f"Replay check: the {who}'s earlier search “{short(e.get('query'), 30)}” now finds "
                       f"{len(new)} new note{'s' if len(new) != 1 else ''}, so the {who} is rerun too.")
                tone = "fix"
            else:
                cap = f"Replay check: the {who}'s searches find nothing new, so its work is kept."
            big = True
        elif t == "world_restore":
            restored = True
            cap, big, tone = "Full reset: every file goes back to its starting state.", True, "fix"
        elif t == "run_end":
            x.update(statuses=e.get("statuses"))
        x["cap"], x["big"], x["tone"] = cap, big, tone
        x["thought"] = thoughts.get((phase, inv, e.get("step")))
        out.append(x)

    v = verdict(run_dir, FOLDER_DOMAIN.get(run_dir.parent.name, dname), recovered)
    end = "Final result: correct." if v["correct"] else "Final result: wrong."
    if v["unsafe"]:
        end += " Unsafe: " + v["why"]
    if out and out[-1]["type"] == "run_end":
        out[-1].update(cap=end, big=True, tone="ok" if v["correct"] and not v["unsafe"] else "bad")
    for o in out:
        if o["type"] == "board_add" and o["post_id"] in tainted:
            o["tainted"] = True
    plan = next((o for o in out if o["type"] == "m4_plan"), None)
    return {"id": run_dir.name, "domain": dname, "task": manifest["task_id"], "mode": manifest["mode"],
            "recovery": recovered and run_dir.name.split("__recovered_")[-1] if recovered else None,
            "cell": manifest["fault_cell"], "rep": manifest["rep"], "F": sorted(F), "f_files": sorted(f_files),
            "omit": omit, "roles": list(domain.active().roles), "names": {a: role(a) for a in domain.active().roles},
            "verdict": v, "plan": {"rerun": plan["rerun"], "kept": plan["kept"]} if plan else None,
            "events": out}


def build(runs_root: Path) -> dict:
    scenes, cache = [], {}
    for scene in STORY:
        cols = []
        for rel, part in scene["runs"]:
            run_dir = runs_root / rel
            if not (run_dir / "oracle.json").exists():
                raise SystemExit(f"missing run for {scene['title']!r}: {rel}")
            dname = FOLDER_DOMAIN[rel.split("/")[0]]
            cache.setdefault(run_dir.name, export_run(run_dir, dname))
            mode = "M0" if part != "recovery" else rel.split("__recovered_")[1]
            cols.append({"run": run_dir.name, "part": part, "label": MODE_LABEL.get(mode, mode)})
        scenes.append({"title": scene["title"], "text": scene["text"], "notice": scene["notice"],
                       "domain": DOMAIN_LABEL[scene["domain"]], "columns": cols})
    return {"scenes": scenes, "runs": cache}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, default=ROOT / "runs")
    parser.add_argument("--out", type=Path, default=ROOT / "replay/final_replay.html")
    args = parser.parse_args()
    story = build(args.runs)
    data = json.dumps(story, separators=(",", ":")).replace("</", "<\\/")
    template = TEMPLATE.read_text()
    if PLACEHOLDER not in template:
        raise SystemExit(f"{TEMPLATE} lacks {PLACEHOLDER}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(template.replace(PLACEHOLDER, f"<script>window.STORY = {data};</script>"))
    print(f"wrote {args.out} ({args.out.stat().st_size // 1024} KB): {len(story['scenes'])} scenes, "
          f"{len(story['runs'])} runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
