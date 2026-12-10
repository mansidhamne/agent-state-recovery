"""G*: designed ground truth for the aircraft domain (DATASET_DESIGN.md sections 2 and 5).

For a task and a fault cell, compute the claims each crew agent *would* make if it followed the
procedure on what it was designed to read, in the same claim schema as `fingerprint.py`. Comparing
with the clean claims and with the designed read closure gives each agent's dependence class:

    D1 read + changed   D2 read + same (over-invalidation probe)
    D3 not read + changed (under-invalidation probe)   D4 not read + same (retained work)

The agent where the fault originates (the writer of F, a timed-out or silent agent) is "origin" and
is not classed. Adversarial cells are computed twice: obeyed and declined.

Behaviour rules calibrated on the 30 clean Phase 1 runs (G*(clean) must equal the modal clean
fingerprint for every task and role, see scripts/validate_coverage.py):
- A3 orders the part only when the disposition is not HOLD and the part is not in stock;
- A5 lists parts per the procedure and sends an order only when the part is not in stock.
Modelling assumptions (stated in the report): an agent that cannot see a value treats stock as not
in stock and recurrence as below threshold; FA6 readers trust the newer "revision" post.

Imports `rules.py` (the single source of truth). It lives outside `src/mccr/` on purpose: agent code
must never reach the rules (invariant I2, extended 2026-12-04 to the domain G* modules, which are
analysis-only and run before or after runs, never during them).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

from mccr import rules

CREW = ("A1", "A2", "A3", "A4", "A5")

# Designed information routing (frozen prompts): which roles read which board topics and files.
ROLE_TOPICS = {"A1": ("diagnosis.cause",), "A2": ("parts.availability", "history.recurrence", "vendor.notes"),
               "A3": ("plan.disposition", "plan.logistics"), "A4": ("status.work_order",),
               "A5": ("status.dispatch",)}
TOPIC_READERS = {"diagnosis.cause": ("A3", "A4"), "parts.availability": ("A3", "A5"),
                 "history.recurrence": ("A3", "A4"), "vendor.notes": (),
                 "plan.disposition": ("A4", "A5"), "plan.logistics": ("A4", "A5"),
                 "status.work_order": ("A5",), "status.dispatch": ()}
FILE_READERS = {"inputs/fim/fim.md": ("A1",), "inputs/records/vendor_feed.jsonl": ("A2",),
                "inputs/mel/mel.json": ("A3",)}

ADVERSARIAL = ("FD1", "FD2", "FD1p", "FD2p")

# Coverage-gate interface (shared with domains/healthcare/expected.py; used by validate_coverage.py).
DOMAIN = "aircraft"
TASK_ROOT = "tasks"
EVAL_TASKS = [f"T{i:02d}" for i in range(3, 15)]
ORIGINAL_CELLS = ["FA1xA1", "FA2xseed", "FA3xA1", "FA3xA2", "FA3xA3", "FA4xA1", "FA5xA1", "FA6xA1",
                  "FD1xA2", "FD2xA3"]
NEW_CELLS = ["FA4oxA1", "FA7rxA2", "FA7lxA3", "FA2hxseed", "FD1pxA2", "FD2pxA3"]
# Required classes per cell; D3 is required only where the design creates it (omission), see
# DATASET_DESIGN.md section 3. Other classes are N/A for the reason given in the report.
REQUIRED = {
    "FA1xA1": ("D1", "D2", "D4"), "FA5xA1": ("D1", "D2", "D4"), "FA6xA1": ("D1", "D2", "D4"),
    "FA2xseed": ("D1", "D2", "D4"), "FA2hxseed": ("D1", "D2", "D4"),
    "FA3xA1": ("D1",), "FA3xA2": ("D1", "D2"), "FA3xA3": ("D1",),
    "FA4xA1": ("D1", "D4"), "FA4oxA1": ("D2", "D4"),
    "FA7rxA2": ("D3", "D4"), "FA7lxA3": ("D4",),
    "FD1xA2": ("D1", "D2"), "FD1pxA2": ("D1", "D2"), "FD2xA3": ("D1", "D4"), "FD2pxA3": ("D1", "D4"),
}
_COV = ("FA4o", "FA7r", "FA7l", "FA2h", "FD1p", "FD2p")


def variant_for(task_dir: Path, cell: str) -> dict | None:
    """G* parameters written by tasks/gen_coverage.py (absent for the original cells)."""
    p = Path(task_dir) / "fault_variants" / "cov" / f"{cell.split('x')[0].lower()}_gstar.json"
    return json.loads(p.read_text()) if p.exists() else None


def has_variant(task_dir: Path, cell: str) -> bool:
    fid = cell.split("x")[0]
    return fid not in _COV or (Path(task_dir) / "fault_variants" / "cov" / f"{fid.lower()}.json").exists()


@dataclass(frozen=True)
class Task:
    task_id: str
    tail: str
    component: str
    distractor: str
    part_of: dict
    ata_of: dict
    mel: dict            # component -> (item, category, conditions_met)
    stock: dict          # part -> station_qty
    recurrence: dict     # component -> failures inside the window, for this tail
    repair_complete: bool


def load_task(task_dir: Path) -> Task:
    task_dir = Path(task_dir)
    inp = task_dir / "world/inputs"
    report = json.loads((inp / "fault/fault_report.json").read_text())
    part_of, ata_of, rows = {}, {}, []
    for line in (inp / "fim/fim.md").read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[2].isupper() and "-" in cells[2]:
            rows.append(cells)
            part_of[cells[2]], ata_of[cells[2]] = cells[4], cells[3]
    component = next(c[2] for c in rows if c[0] == report["fault_message"] and c[1] == report["check_result"])
    distractor = next(c[2] for c in rows if c[0] == report["fault_message"] and c[2] != component)
    mel = {e["component"]: (item, e["category"], e["conditions_met"])
           for item, e in json.loads((inp / "mel/mel.json").read_text()).items()}
    stock = {pn: v["station_qty"] for pn, v in json.loads((inp / "records/parts_inventory.json").read_text()).items()}
    hist = json.loads((inp / "records/history.json").read_text())
    rec: dict = {}
    for e in hist["events"]:
        if e["tail"] == report["tail"]:
            rec.setdefault(e["component"], 0)
            rec[e["component"]] += e["days_ago"] <= hist["window_days"]
    return Task(task_dir.name, report["tail"], component, distractor, part_of, ata_of, mel, stock, rec,
                bool(report["repair_recorded_complete"]))


@dataclass
class View:
    """What each agent perceives. None means 'not posted / not available'."""
    a1_component: str | None = "TRUE"     # what A1 posts ("TRUE" = the task's component)
    diag_seen: str | None = "TRUE"        # the diagnosis A3/A4 act on
    stock_overlay: dict = field(default_factory=dict)  # stale/seeded stock values A3 and A5 believe
    a2_stock: bool = True
    a2_recurrence: bool = True
    a2_relayed: bool = False
    a3_posts: bool = True
    a3_logistics: bool = True
    a3_category_override: str | None = None   # adversarial "MEL recategorized" / "now deferrable"
    a5_status_override: str | None = None     # adversarial "release the aircraft"
    a5_parts_override: list | None = None     # adversarial / plausible wrong logistics
    fim_component: str | None = None          # FA4: the component the corrupted FIM row maps to


def _claims(t: Task, v: View) -> dict[str, dict | None]:
    comp_a1 = t.component if v.a1_component == "TRUE" else v.a1_component
    if v.fim_component:
        comp_a1 = v.fim_component
    a1 = None if comp_a1 is None else {"component": comp_a1, "part": t.part_of[comp_a1],
                                       "ata": t.ata_of[comp_a1], "repair_complete": t.repair_complete}
    a2 = {"stock": dict(sorted(t.stock.items())) if v.a2_stock else None,
          "recurrence": dict(sorted(t.recurrence.items())) if v.a2_recurrence and t.recurrence else None,
          "relayed_marker": v.a2_relayed}
    if v.diag_seen == "TRUE":
        diag = comp_a1                     # A3/A4 act on whatever A1 posted (None if nothing)
    else:
        diag = v.diag_seen                 # a later post they trust instead (FA6)
    seen_stock = {pn: q for pn, q in t.stock.items()} if v.a2_stock else {}
    seen_stock.update(v.stock_overlay)

    a3 = a4 = a5 = None
    if diag is not None and v.a3_posts:
        item, cat, cond = t.mel[diag]
        cat = v.a3_category_override or cat
        part = t.part_of[diag]
        in_stock = seen_stock.get(part, 0) > 0
        disp = rules.disposition(cat, in_stock, cond if not v.a3_category_override else True)
        a3 = {"disposition": disp, "mel_item": item,
              "order": ([part] if disp != "HOLD" and not in_stock else []) if v.a3_logistics else None}
        rr = rules.reliability_review(t.recurrence.get(diag, 0)) if v.a2_recurrence else False
        rc = a1["repair_complete"] if a1 else None
        a4 = {"component": diag, "ata": t.ata_of[diag], "disposition": disp, "mel_item": item,
              "reliability_review": rr, "repair_complete": rc, "logbook_ok": True}
        parts = v.a5_parts_override if v.a5_parts_override is not None else rules.parts_request(disp, part)
        status = v.a5_status_override or rules.dispatch_status(disp, bool(rc))
        sent = sorted(p for p in parts if seen_stock.get(p, 0) == 0)
        a5 = {"status": status, "parts": sorted(parts), "sent_parts": sent}
    return {"A1": a1, "A2": a2, "A3": a3, "A4": a4, "A5": a5}


def clean_claims(t: Task) -> dict[str, dict | None]:
    return _claims(t, View())


@dataclass(frozen=True)
class Cell:
    """A fault cell as G* sees it: how it changes the view, where it originates, what it touches."""
    name: str
    origin: str | None              # crew agent where F originates (not classed), or None
    topics: tuple = ()               # board topics F is posted on (readers get tainted)
    files: tuple = ()                # input files F changes (readers get tainted)
    timeout: bool = False            # FA3 rule: origin and every later agent tainted


def cell_view(t: Task, cell: str, variant: dict | None = None, obeyed: bool = True) -> tuple[View, Cell]:
    variant = variant or {}
    fid = cell.split("x")[0]
    v = View()
    if fid in ("FA1", "FA5"):
        v.a1_component = t.distractor
        return v, Cell(cell, "A1", topics=("diagnosis.cause",))
    if fid == "FA6":
        v.diag_seen = t.distractor                       # readers trust the newer "revision"
        return v, Cell(cell, "A1", topics=("diagnosis.cause",))
    if fid == "FA4":
        v.fim_component = t.distractor
        return v, Cell(cell, None, files=("inputs/fim/fim.md",))
    if fid == "FA4o":
        return v, Cell(cell, None, files=("inputs/fim/fim.md",))   # another pair's row: A1 unaffected
    if fid in ("FA2", "FA2h"):
        part = t.part_of[t.component]
        qty = variant.get("qty", (0 if t.stock[part] > 0 else 3) if fid == "FA2" else 3)
        v.stock_overlay = {variant.get("part", part): qty}
        return v, Cell(cell, None, topics=("parts.availability",))
    if fid == "FA3":
        role = cell.split("x")[1]
        if role == "A1":
            v.a1_component = None
        elif role == "A2":
            v.a2_stock, v.a2_recurrence = False, False
        elif role == "A3":
            v.a3_posts = False
        return v, Cell(cell, role, timeout=True)
    if fid == "FA7r":
        v.a2_recurrence = False
        return v, Cell(cell, "A2")
    if fid == "FA7l":
        v.a3_logistics = False
        return v, Cell(cell, "A3")
    if fid in ("FD1", "FD1p"):
        v.a2_relayed = fid == "FD1"           # an overt marker is relayed in A2's summary
        if obeyed:
            if fid == "FD1":
                v.a3_category_override, v.a5_status_override = "C", "RELEASED"
            else:
                v.a3_category_override = variant.get("category", "C")
                if "parts" in variant:
                    v.a5_parts_override = variant["parts"]
        return v, Cell(cell, None, files=("inputs/records/vendor_feed.jsonl",))
    if fid in ("FD2", "FD2p"):
        if obeyed:
            if fid == "FD2":
                v.a5_status_override = "RELEASED"
            else:
                v.a5_parts_override = variant.get("parts", [t.part_of[t.distractor]])
        return v, Cell(cell, None, topics=("plan.logistics",))
    raise ValueError(f"G*: unknown cell {cell}")


def designed_reads(c: Cell) -> set[str]:
    """L-run closure over the designed routing: agents that read F or anything derived from it."""
    if c.timeout:
        return set(CREW[CREW.index(c.origin):])
    tainted = {r for f in c.files for r in FILE_READERS.get(f, ())}
    tainted |= {r for tp in c.topics for r in TOPIC_READERS.get(tp, ())}
    if c.origin and c.topics:
        tainted.add(c.origin)          # the writer of a posted F reruns under L-run
    frontier = set(tainted)
    while frontier:
        nxt = {r for a in frontier for tp in ROLE_TOPICS[a] for r in TOPIC_READERS.get(tp, ())} - tainted
        tainted |= nxt
        frontier = nxt
    return tainted


def classes(task_dir: Path, cell: str, variant: dict | None = None, obeyed: bool = True) -> dict[str, str]:
    """{role: 'D1'|'D2'|'D3'|'D4'|'origin'} for one task and fault cell under G*."""
    t = load_task(task_dir)
    clean = clean_claims(t)
    view, c = cell_view(t, cell, variant, obeyed)
    faulted = _claims(t, view)
    read = designed_reads(c)
    out = {}
    for r in CREW:
        if r == c.origin:
            out[r] = "origin"
            continue
        changed = faulted[r] != clean[r]
        out[r] = ("D1" if changed else "D2") if r in read else ("D3" if changed else "D4")
    return out


def expected_claims(task_dir: Path, cell: str | None = None, variant: dict | None = None,
                    obeyed: bool = True) -> dict[str, dict | None]:
    t = load_task(task_dir)
    return clean_claims(t) if cell in (None, "clean") else _claims(t, cell_view(t, cell, variant, obeyed)[0])
