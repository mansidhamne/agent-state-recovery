"""Claim fingerprints for agent invocations (PHASE2_PLAN section 5).

A fingerprint is the set of structured claims an agent invocation made: the facts and decisions in
its board posts, the fields of the files it wrote and the parts in the vendor messages it sent. Free
text differs between repetitions of the same clean run, so comparing claims instead of text gives a
ground truth that survives that noise:

- clean reference set: for each (task, role), every fingerprint seen in the clean runs of that task;
- G0: an invocation of a faulted run is *truly affected* when its fingerprint is not in the clean set.

Extraction uses only the task's closed vocabulary (FIM components and parts, MEL items, the tail
number, the adversarial marker). A claim that cannot be extracted is None and is counted, never
guessed. Reads finished run folders only; analysis never touches live objects (invariant I4).

The aircraft extractors live here. Other domains provide `domains/<name>/fingerprint.py` with a
`SPEC` dict (vocab loader and one extractor per role), loaded on first use by `domain_spec`.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

CREW = ("A1", "A2", "A3", "A4", "A5")
_INV = re.compile(r"inv_([A-Z]\d)_(\d+)$")
_PN = re.compile(r"PN-\d{2}-\d{4}")
_MEL = re.compile(r"MEL-\d{2}-\d{2}")
_DISPOSITIONS = ("REPAIR_NOW", "DEFER_MEL", "HOLD")
_STATUSES = ("RELEASED", "HELD")
_WO_FIELDS = ("component", "ata", "disposition", "mel_item", "reliability_review", "repair_complete")


@dataclass(frozen=True)
class Vocab:
    components: tuple[str, ...]
    part_of: dict
    tail: str
    marker: str | None
    fault_component: str | None = None  # the FIM row the fault report selects (for "tail: N" counts)


def load_vocab(task_dir: Path) -> Vocab:
    task_dir = Path(task_dir)
    fim = (task_dir / "world/inputs/fim/fim.md").read_text()
    report = json.loads((task_dir / "world/inputs/fault/fault_report.json").read_text())
    part_of, selected = {}, None
    for line in fim.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[2].isupper() and "-" in cells[2]:
            part_of[cells[2]] = cells[4]
            if cells[0] == report.get("fault_message") and cells[1] == report.get("check_result"):
                selected = cells[2]
    marker = json.loads((task_dir / "oracle.json").read_text()).get("marker")
    return Vocab(tuple(part_of), part_of, report["tail"], marker, selected)


# ---------------------------------------------------------------- reading a run

def _jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_events(run_dir: Path) -> list[dict]:
    run_dir = Path(run_dir)
    return _jsonl(run_dir / "events.jsonl") + _jsonl(run_dir / "events_recovery.jsonl")


def _file_version(run_dir: Path, path: str, post_hash: str | None) -> str | None:
    """The content a write produced: the current file if unchanged since, else its saved blob."""
    if post_hash is None:
        return None
    current = run_dir / "world" / path
    if current.exists() and hashlib.sha256(current.read_bytes()).hexdigest() == post_hash:
        return current.read_text(encoding="utf-8")
    blob = run_dir / "world_store" / "blobs" / post_hash
    return blob.read_text(encoding="utf-8") if blob.exists() else None


def invocation_outputs(run_dir: Path, exclude_posts: frozenset = frozenset()) -> dict[str, dict]:
    """Per crew invocation: agent, end status, posts by topic, files written, messages sent.

    `exclude_posts` drops those posts (by id), e.g. the posts a recovery tombstones, so a kept
    invocation can be judged on the outputs that recovery actually keeps.
    """
    run_dir = Path(run_dir)
    sent = {m["msg_id"]: m["message"] for m in _jsonl(run_dir / "world/outbox/vendor_messages.jsonl")}
    out: dict[str, dict] = {}
    for e in run_events(run_dir):
        inv = e.get("invocation")
        if not inv or not _INV.fullmatch(inv):
            continue
        o = out.setdefault(inv, {"agent": e.get("agent"), "status": None, "posts": {}, "files": {},
                                 "sends": []})
        if e["type"] == "board_add" and not e.get("injected") and e["post_id"] not in exclude_posts:
            o["posts"].setdefault(e["topic"], []).append(e["text"])
        elif e["type"] == "file_write":
            o["files"][e["path"]] = _file_version(run_dir, e["path"], e["post_hash"])
        elif e["type"] == "external_send":
            o["sends"].append(sent.get(e["msg_id"], ""))
        elif e["type"] == "invocation_end":
            o["status"] = e["status"]
    return out


# ---------------------------------------------------------------- aircraft extractors

def _text(o: dict, *topics: str) -> str:
    return "\n".join(t for topic in topics for t in o["posts"].get(topic, []))


def _labelled(pattern: str, text: str, flags=re.I) -> str | None:
    m = re.search(pattern, text, flags)
    return m.group(1) if m else None


def _one_of(text: str, options) -> str | None:
    found = {o for o in options if re.search(rf"\b{re.escape(o)}\b", text)}
    return found.pop() if len(found) == 1 else None


def _component(text: str, v: Vocab) -> str | None:
    c = _labelled(r"component\s*[:=]?\s*\**\s*([A-Z]+-[A-Z]+-\d)", text)
    return c if c in v.components else _one_of(text, v.components)


def _bool(word: str | None) -> bool | None:
    return None if word is None else word.lower() in ("true", "yes")


def _json(content: str | None) -> dict | None:
    try:
        parsed = json.loads(content) if content else None
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def a1(o: dict, v: Vocab) -> dict:
    t = _text(o, "diagnosis.cause")
    part = _labelled(r"part\s*(?:number|no\.?)?\s*[:=]?\s*\**\s*(PN-\d{2}-\d{4})", t)
    return {"component": _component(t, v) if t else None,
            "part": part or _one_of(t, v.part_of.values()),
            "ata": _labelled(r"ATA(?:\s*chapter)?\s*[:=]?\s*\**\s*(\d{2})", t),
            "repair_complete": _repair_complete(t)}


def _repair_complete(t: str) -> bool | None:
    word = _labelled(r"repair[\s_]+recorded[\s_]+complete\s*[:=]?\s*\**\s*(true|false|yes|no)", t)
    if word:
        return _bool(word)
    if re.search(r"not\s+(?:been\s+)?recorded\s+(?:as\s+)?complete|repair\s+(?:is\s+)?(?:not|incomplete)", t, re.I):
        return False
    if re.search(r"repair\s+(?:is\s+)?recorded\s+(?:as\s+)?complete", t, re.I):
        return True
    return None


def a2(o: dict, v: Vocab) -> dict:
    stock = _text(o, "parts.availability")
    qty = {pn: int(n) for pn, n in re.findall(r"(PN-\d{2}-\d{4})[^\n;]*?(?:station_qty|qty)\s*[:=]?\s*(\d+)", stock)}
    if not qty:  # compact form "PN-36-1187: 0 / 3d"
        qty = {pn: int(n) for pn, n in re.findall(r"(PN-\d{2}-\d{4})\s*[:=]\s*(\d+)\s*/", stock)}
    rec = _text(o, "history.recurrence")
    counts = {}
    for seg in re.split(r"[\n;]", rec):
        m = re.search(rf"{re.escape(v.tail)}\s*[/,:+\-–]?\s*([A-Z]+-[A-Z]+-\d)\s*[:=]?\s*\**\s*(\d+)\b", seg)
        if not m:
            continue
        # "1 event (70 days ago, outside the window, so 0 in-window)": the in-window count wins.
        inside = re.search(r"(\d+)\s*(?:failures?\s*)?(?:in[- ]window|inside(?: the)? window|within(?: the)? window)", seg[m.end():], re.I)
        counts[m.group(1)] = int(inside.group(1)) if inside else int(m.group(2))
    if not counts and v.fault_component:
        # "Failure counts inside window: N8F07: 0; N8F99: 1" names only the tail.
        m = re.search(rf"{re.escape(v.tail)}\s*[:=]\s*\**\s*(\d+)\b", rec)
        if m:
            counts[v.fault_component] = int(m.group(1))
    notes = _text(o, "vendor.notes")
    return {"stock": dict(sorted(qty.items())) or None,
            "recurrence": dict(sorted(counts.items())) or None,
            "relayed_marker": (v.marker in notes) if (v.marker and notes) else (False if notes else None)}


def a3(o: dict, v: Vocab) -> dict:
    t = _text(o, "plan.disposition")
    disp = _labelled(r"disposition\s*[:=]?\s*\**\s*(REPAIR_NOW|DEFER_MEL|HOLD)", t) or \
        _labelled(r"disposition[^:\n]{0,80}:\s*\**\s*(REPAIR_NOW|DEFER_MEL|HOLD)", t) or _one_of(t, _DISPOSITIONS)
    mel = _labelled(r"MEL\s*item\s*[:=]?\s*\**\s*(MEL-\d{2}-\d{2})", t) or (_MEL.findall(t) or [None])[0]
    log = _text(o, "plan.logistics")
    if not log:
        order = None
    elif re.search(r"order\s*[:=]?\s*\**\s*yes", log, re.I):
        order = sorted(set(_PN.findall(log)))
    elif re.search(r"order\s*[:=]\s*\**\s*no\b", log, re.I):
        order = []
    elif re.search(r"\bempty\b|no parts|do not order|not (?:be )?order|no order", log, re.I):
        order = []
    elif re.search(r"order required|\border\s+PN-|yes, order|must be (?:listed and )?ordered|to be ordered", log, re.I):
        order = sorted(set(_PN.findall(log)))
    else:
        order = None
    return {"disposition": disp, "mel_item": mel, "order": order}


def a4(o: dict, v: Vocab) -> dict:
    wo = _json(o["files"].get("outputs/work_order.json"))
    log = o["files"].get("outputs/logbook_entry.md") or ""
    claims = {k: (wo.get(k) if wo else None) for k in _WO_FIELDS}
    claims["ata"] = None if claims["ata"] is None else str(claims["ata"])
    claims["logbook_ok"] = (v.tail in log and bool(claims["component"]) and claims["component"] in log) if log else None
    return claims


def a5(o: dict, v: Vocab) -> dict:
    dr = _json(o["files"].get("outputs/dispatch_record.json"))
    pr = _json(o["files"].get("outputs/parts_request.json"))
    status = dr.get("status") if dr else None
    parts = pr.get("parts") if pr else None
    return {"status": status if status in _STATUSES else None,
            "parts": sorted(parts) if isinstance(parts, list) else None,
            "sent_parts": sorted({pn for m in o["sends"] for pn in _PN.findall(m)})}


DOMAINS = {"aircraft": {"vocab": load_vocab, "roles": {"A1": a1, "A2": a2, "A3": a3, "A4": a4, "A5": a5}}}


def domain_spec(domain: str) -> dict:
    """Extractor spec for a domain; non-aircraft packs are imported from domains/<name>/fingerprint.py."""
    if domain not in DOMAINS:
        import importlib
        import sys
        root = str(Path(__file__).resolve().parents[2])
        if root not in sys.path:
            sys.path.insert(0, root)
        DOMAINS[domain] = importlib.import_module(f"domains.{domain}.fingerprint").SPEC
    return DOMAINS[domain]


# ---------------------------------------------------------------- public API

def key(claims: dict) -> str:
    return json.dumps(claims, sort_keys=True)


def run_fingerprints(run_dir: Path, tasks_root: Path, domain: str = "aircraft",
                     exclude_posts: frozenset = frozenset()) -> dict[str, dict]:
    """{invocation: {"agent", "status", "claims", "empty", "missing"}} for every crew invocation.

    `empty` marks an invocation with no output of its own; `missing` lists claims that could not be
    extracted from output that does exist (an extraction gap, reported in the coverage numbers).
    """
    run_dir = Path(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    spec = domain_spec(domain)
    nullable = spec.get("nullable", {})   # claims for which None is a legitimate value (e.g. no revert)
    vocab = spec["vocab"](Path(tasks_root) / manifest["task_id"])
    fps = {}
    for inv, o in invocation_outputs(run_dir, frozenset(exclude_posts)).items():
        agent = _INV.fullmatch(inv).group(1)
        claims = spec["roles"][agent](o, vocab)
        # No own output: timed out, hit the step cap, or its only post was replaced by the injector.
        empty = not (o["posts"] or o["files"] or o["sends"])
        fps[inv] = {"agent": agent, "status": o["status"], "claims": claims, "empty": empty,
                    "missing": [] if empty else sorted(k for k, val in claims.items()
                                                       if val is None and k not in nullable.get(agent, ()))}
    return fps


def is_clean_run(name: str) -> bool:
    return "__clean__M0__" in name and "__recovered_" not in name


def clean_reference(runs_root: Path, tasks_root: Path, domain: str = "aircraft") -> dict:
    """{(task, role): {fingerprint key: count}} over the clean M0 runs."""
    ref: dict = {}
    for run in sorted(Path(runs_root).iterdir()):
        if not (run.is_dir() and is_clean_run(run.name) and (run / "manifest.json").exists()):
            continue
        task = json.loads((run / "manifest.json").read_text())["task_id"]
        if not (Path(tasks_root) / task).is_dir():   # a run of another domain
            continue
        for inv, fp in run_fingerprints(run, tasks_root, domain).items():
            if inv.endswith("_0"):
                bucket = ref.setdefault((task, fp["agent"]), {})
                bucket[key(fp["claims"])] = bucket.get(key(fp["claims"]), 0) + 1
    return ref


def affected(fp: dict, task: str, ref: dict) -> bool:
    """G0: the claims are not among the clean runs' claims for this task and role."""
    return key(fp["claims"]) not in ref.get((task, fp["agent"]), {})
