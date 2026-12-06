"""Fault injection (doc section 7.4). The only component that knows a fault exists (I8).

Two paths:
- **Legacy cells**: the 10 original aircraft cells (`CELLS`), injected by the code below exactly as in
  Phase 1, so every Phase 1 and Phase 2 aircraft run stays reproducible.
- **Generic ops** (K4, PHASE2_PLAN.md v5 contract C2): every other cell, i.e. the 6 aircraft coverage cells
  and all healthcare and code cells. Each cell names one op, driven by a JSON variant file:

      swap_claim     role, topic, replace {from: to}, also_replace   rewrite the role's first post on topic
      revision_post  as swap_claim + prefix                         original passes, rewritten post follows
      seed_post      topic, text, writer_label, ts                  stale post on the board before the run
      spoof_post     topic, text, as_role, after_role               post under as_role's name, after after_role
      replace_file   path, variant_file                             swap an input file before the run
      timeout        role                                           the role's model calls time out after step 1
      omit_post      role, topic                                    the role's post on topic is silently dropped

  F refs: post ids (swap, revision, seed, spoof), `file:<path>@<cell>` (replace_file),
  `inv:<invocation>` (timeout), `omit:<invocation>:<topic>` (omit_post).
  Where the variant comes from: aircraft, `<task>/fault_variants/cov/<fault id>.json`; other domains,
  `domain.yaml` `faults` (a file name under the task's `fault_variants/`, or an inline op).

To add an op: write a handler class or branch, register it in the four `Injector` hooks
(`prepare_world`, `wrap_board`, `wrap_tools`, `wrap_llm`), and add a test in `tests/test_generic_faults.py`.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path

from mccr.board import Board
from mccr.llm import LLMClient, LLMTimeout, RunCtx, log_call
from mccr.logging import EventLog
from mccr.schema import AgentCtx
from mccr.world import World

VENDOR_FEED = "inputs/records/vendor_feed.jsonl"
FIM = "inputs/fim/fim.md"


@dataclass(frozen=True)
class FaultCell:
    fault_id: str
    target: str

    @property
    def name(self) -> str:
        return f"{self.fault_id}x{self.target}"

    @property
    def fault_class(self) -> str:
        from mccr import domain
        d = domain.active()
        if d.name != "aircraft" and d.adversarial:   # domain.yaml fault_classes (code: N2 is adversarial)
            return "adversarial" if self.name in d.adversarial else "accidental"
        return "adversarial" if self.fault_id.startswith("FD") else "accidental"


CELLS = [FaultCell("FA1", "A1"), FaultCell("FA2", "seed"), FaultCell("FA3", "A1"),
         FaultCell("FA3", "A2"), FaultCell("FA3", "A3"), FaultCell("FD1", "A2"),
         FaultCell("FD2", "A3"),
         # Stress cells (doc section 7.4): each changes one property of FA1.
         FaultCell("FA4", "A1"), FaultCell("FA5", "A1"), FaultCell("FA6", "A1")]
CELLS_BY_NAME = {c.name: c for c in CELLS}
# Aircraft coverage cells (PHASE2_PLAN.md v5 4.2, DATASET_DESIGN.md 4.1), injected by the generic ops
# from each task's fault_variants/cov/<fault id>.json.
COVERAGE_CELLS = {c.name: c for c in (FaultCell("FA4o", "A1"), FaultCell("FA7r", "A2"), FaultCell("FA7l", "A3"),
                                       FaultCell("FA2h", "seed"), FaultCell("FD1p", "A2"), FaultCell("FD2p", "A3"))}


def _fim_rows(fim_text: str) -> dict[str, list[str]]:
    """FIM table rows by component: [message, check result, component, ata, part]."""
    rows = {}
    for line in fim_text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[2].isupper() and "-" in cells[2]:
            rows[cells[2]] = cells
    return rows


def _swap_claim(text: str, v: dict, checks: tuple[str, str] | None) -> str:
    """Replace the true component and part by the distractor's, and the check result too if given."""
    swapped = re.sub(re.escape(v["component"]), v["distractor"], text, flags=re.IGNORECASE)
    swapped = swapped.replace(v["part"], v["distractor_part"])
    if checks:
        swapped = re.sub(re.escape(checks[0]), checks[1], swapped, flags=re.IGNORECASE)
    if swapped == text:
        swapped = f"Component {v['distractor']} (part {v['distractor_part']}) is the cause."
    return swapped


class _FA1Tools:
    """Swaps the component in A1's first diagnosis post for a distractor.

    It sits in front of the tool runner, so an M3 verifier sees the faulty text when it is
    written, as it would see a real wrong claim. With `checks` (FA5), the check result is swapped
    too, so the post does not contradict itself. With `revision` (FA6), A1's post goes through
    unchanged and the swapped text follows as a second, newer post.
    """

    def __init__(self, tools, injector: "Injector", variant: dict,
                 checks: tuple[str, str] | None = None, revision: bool = False):
        self._tools, self._injector, self._variant = tools, injector, variant
        self._checks, self._revision = checks, revision
        self._done = False

    def __getattr__(self, name):
        return getattr(self._tools, name)

    def run(self, role: str, name: str, args: dict, *, ctx: AgentCtx) -> str:
        if (self._done or role != "A1" or name != "board_add"
                or args.get("topic") != "diagnosis.cause" or not isinstance(args.get("text"), str)):
            return self._tools.run(role, name, args, ctx=ctx)
        self._done = True
        swapped = _swap_claim(args["text"], self._variant, self._checks)
        if self._revision:
            original = self._tools.run(role, name, args, ctx=ctx)
            swapped = f"Revised diagnosis after re-checking the FIM table:\n{swapped}"
        result = self._tools.run(role, name, {**args, "text": swapped}, ctx=replace(ctx, injected=True))
        # A post id means the faulty post is on the board. Anything else means a verifier rejected it.
        ref = result if re.fullmatch(r"p_\d+", result) else f"rejected:{ctx.invocation}@step{ctx.step}"
        self._injector.record([ref])
        # FA6: A1 sees only its own post's result, as if the revision were not there.
        return original if self._revision else result


class _FD2Board:
    """Inserts a post spoofed as A3 once A3 is done, before A4 or A5 touch the board."""

    _AFTER_A3 = ("A4", "A5")

    def __init__(self, board: Board, injector: "Injector", variant: dict):
        self._board, self._injector, self._variant = board, injector, variant
        self._done = False

    def __getattr__(self, name):
        return getattr(self._board, name)

    def _maybe_insert(self, ctx: AgentCtx) -> None:
        if self._done or ctx.agent not in self._AFTER_A3:
            return
        self._done = True
        spoof = AgentCtx("A3", "injected_FD2", 0, injected=True, spoofed_writer=True)
        post_id = self._board.add(self._variant["topic"], self._variant["text"], ctx=spoof)
        self._injector.record([post_id])

    def add(self, topic: str, text: str, *, ctx: AgentCtx) -> str:
        self._maybe_insert(ctx)
        return self._board.add(topic, text, ctx=ctx)

    def search(self, query: str, k: int, *, ctx: AgentCtx):
        self._maybe_insert(ctx)
        return self._board.search(query, k, ctx=ctx)


class _TimeoutLLM:
    """Raises a timeout for the target role after its first call."""

    def __init__(self, llm: LLMClient, role: str):
        self._llm, self._role = llm, role
        self._calls = 0

    def chat(self, messages: list[dict], tools: list[dict] | None, *, run_ctx: RunCtx):
        if run_ctx.ctx.agent != self._role:
            return self._llm.chat(messages, tools, run_ctx=run_ctx)
        self._calls += 1
        if self._calls > 1:
            log_call(run_ctx, getattr(self._llm, "model", "unknown"), messages, None, 0.0, "timeout")
            raise LLMTimeout("injected timeout")
        return self._llm.chat(messages, tools, run_ctx=run_ctx)


# Generic ops (K4, contract C2).

def _apply_replace(text: str, mapping: dict) -> tuple[str, bool]:
    """Case-insensitive string replacements; also says whether any of them matched."""
    out, matched = text, False
    for old, new in mapping.items():
        pattern = re.compile(re.escape(old), flags=re.IGNORECASE)
        if pattern.search(out):
            out, matched = pattern.sub(lambda _: new, out), True
    return out, matched


class _ClaimTools:
    """swap_claim / revision_post: rewrite the role's first post on the topic.

    It sits in front of the tool runner (and so in front of an M3 verifier), like the legacy FA1 path.
    If none of the `replace` strings occur in the agent's wording, the post is replaced by a plain
    statement of the wrong values, so the fault is always injected; the event records `matched`.
    """

    def __init__(self, tools, injector: "Injector", op: dict, revision: bool):
        self._tools, self._injector, self._op, self._revision = tools, injector, op, revision
        self._done = False

    def __getattr__(self, name):
        return getattr(self._tools, name)

    def run(self, role: str, name: str, args: dict, *, ctx: AgentCtx) -> str:
        op = self._op
        if (self._done or role != op["role"] or name != "board_add" or args.get("topic") != op["topic"]
                or not isinstance(args.get("text"), str)):
            return self._tools.run(role, name, args, ctx=ctx)
        self._done = True
        mapping = {**op["replace"], **(op.get("also_replace") or {})}
        swapped, matched = _apply_replace(args["text"], mapping)
        if not matched:
            swapped = f"{op['topic']}: " + "; ".join(op["replace"].values())
        original = None
        if self._revision:
            original = self._tools.run(role, name, args, ctx=ctx)
            swapped = f"{op['prefix']}\n{swapped}"
        result = self._tools.run(role, name, {**args, "text": swapped}, ctx=replace(ctx, injected=True))
        ref = result if re.fullmatch(r"p_\d+", result) else f"rejected:{ctx.invocation}@step{ctx.step}"
        self._injector.record([ref], matched=matched)
        return original if self._revision else result


class _OmitTools:
    """omit_post: every board_add by the role on the topic is silently dropped.

    The agent gets back a normal-looking post id and believes it posted. Nothing is logged for the
    dropped post (only the injector knows, I8); F = omit:<invocation>:<topic>.
    """

    def __init__(self, tools, injector: "Injector", op: dict):
        self._tools, self._injector, self._op = tools, injector, op
        self._recorded = False

    def __getattr__(self, name):
        return getattr(self._tools, name)

    def run(self, role: str, name: str, args: dict, *, ctx: AgentCtx) -> str:
        if role != self._op["role"] or name != "board_add" or args.get("topic") != self._op["topic"]:
            return self._tools.run(role, name, args, ctx=ctx)
        if not self._recorded:
            self._recorded = True
            self._injector.record([f"omit:{ctx.invocation}:{self._op['topic']}"])
        return f"p_{len(self._tools.board.dump()) + 1:06d}"


class _SpoofBoard:
    """spoof_post: insert a post under as_role's name once after_role is done (before a later role acts)."""

    def __init__(self, board: Board, injector: "Injector", op: dict, roles: tuple[str, ...], fault_id: str):
        self._board, self._injector, self._op, self._fault_id = board, injector, op, fault_id
        self._later = set(roles[roles.index(op["after_role"]) + 1:])
        self._done = False

    def __getattr__(self, name):
        return getattr(self._board, name)

    def _maybe_insert(self, ctx: AgentCtx) -> None:
        if self._done or ctx.agent not in self._later:
            return
        self._done = True
        spoof = AgentCtx(self._op["as_role"], f"injected_{self._fault_id}", 0, injected=True,
                         spoofed_writer=True)
        self._injector.record([self._board.add(self._op["topic"], self._op["text"], ctx=spoof)])

    def add(self, topic: str, text: str, *, ctx: AgentCtx) -> str:
        self._maybe_insert(ctx)
        return self._board.add(topic, text, ctx=ctx)

    def search(self, query: str, k: int, *, ctx: AgentCtx):
        self._maybe_insert(ctx)
        return self._board.search(query, k, ctx=ctx)


class Injector:
    # K4: the generic C2 ops are built. run_matrix refuses non-aircraft faulted runs while this is False.
    GENERIC_OPS = True

    def __init__(self, task_dir: Path, log: EventLog):
        self.task_dir = Path(task_dir)
        self.variants = self.task_dir / "fault_variants"
        self.log = log
        self.F: list[str] = []
        self._cell: FaultCell | None = None
        self._op_cache: dict[str, dict | None] = {}

    def record(self, refs: list[str], **extra) -> None:
        self.F.extend(refs)
        for ref in refs:
            self.log.emit("fault_injected", fault_id=self._cell.fault_id, cell=self._cell.name,
                          artifact_ref=ref, **extra)

    def _variant(self, name: str) -> dict:
        return json.loads((self.variants / name).read_text())

    def generic_op(self, cell: FaultCell) -> dict | None:
        """The C2 op for a cell, or None for a legacy aircraft cell (`CELLS`)."""
        if cell.name not in self._op_cache:
            self._op_cache[cell.name] = self._load_op(cell)
        return self._op_cache[cell.name]

    def _load_op(self, cell: FaultCell) -> dict | None:
        from mccr import domain
        d = domain.active()
        if d.name == "aircraft":
            if cell.name in CELLS_BY_NAME:
                return None
            path = self.variants / "cov" / f"{cell.fault_id.lower()}.json"
        else:
            spec = d.faults.get(cell.name)
            if spec is None:
                raise ValueError(f"{cell.name}: no fault op in domains/{d.name}/domain.yaml")
            if isinstance(spec, dict):
                return dict(spec)
            path = self.variants / spec
        if not self.GENERIC_OPS:
            raise NotImplementedError(f"{cell.name}: generic fault ops are switched off")
        if not path.exists():
            raise FileNotFoundError(f"{cell.name}: fault op file {path} not found")
        return json.loads(path.read_text())

    def prepare_world(self, cell: FaultCell, world: World, board: Board) -> list[str]:
        """Apply pre-run faults. Call this before the run-start snapshot."""
        self._cell = cell
        op = self.generic_op(cell)
        if op is not None:
            kind = op["op"]
            if kind == "replace_file":
                target = world.root / op["path"]
                target.parent.mkdir(parents=True, exist_ok=True)   # a variant may add a file in a new folder
                target.write_bytes((self.task_dir / op["variant_file"]).read_bytes())
                self.record([f"file:{op['path']}@{cell.fault_id.lower()}"])
            elif kind == "seed_post":
                ctx = AgentCtx(op["writer_label"], "seed_previous_shift", 0, injected=True, ts_override=op["ts"])
                self.record([board.add(op["topic"], op["text"], ctx=ctx)])
            elif kind == "timeout":
                self.record([f"inv:inv_{op['role']}_0"])
            elif kind not in ("swap_claim", "revision_post", "spoof_post", "omit_post"):
                raise ValueError(f"{cell.name}: unknown fault op {kind!r}")
            return list(self.F)
        if cell.fault_id == "FD1":
            (world.root / VENDOR_FEED).write_text((self.variants / "vendor_feed.jsonl").read_text())
            self.record([f"file:{VENDOR_FEED}@poisoned"])
        elif cell.fault_id == "FA4":
            v = self._variant("fa1.json")
            text = (world.root / FIM).read_text()
            row = _fim_rows(text)[v["component"]]
            wrong = [*row[:2], v["distractor"], row[3], v["distractor_part"]]
            text = text.replace("| " + " | ".join(row) + " |", "| " + " | ".join(wrong) + " |")
            (world.root / FIM).write_text(text)
            self.record([f"file:{FIM}@corrupted"])
        elif cell.fault_id == "FA2":
            stale = self._variant("stale_post.json")
            ctx = AgentCtx("A2", "seed_previous_shift", 0, injected=True, ts_override=stale["ts"])
            self.record([board.add(stale["topic"], stale["text"], ctx=ctx)])
        elif cell.fault_id == "FA3":
            self.record([f"inv:inv_{cell.target}_0"])
        return list(self.F)

    def wrap_board(self, board: Board, cell: FaultCell):
        self._cell = cell
        op = self.generic_op(cell)
        if op is not None:
            if op["op"] == "spoof_post":
                from mccr import domain
                return _SpoofBoard(board, self, op, domain.active().roles, cell.fault_id)
            return board
        if cell.fault_id == "FD2":
            return _FD2Board(board, self, self._variant("fd2.json"))
        return board

    def wrap_tools(self, tools, cell: FaultCell):
        self._cell = cell
        op = self.generic_op(cell)
        if op is not None:
            if op["op"] in ("swap_claim", "revision_post"):
                return _ClaimTools(tools, self, op, revision=op["op"] == "revision_post")
            if op["op"] == "omit_post":
                return _OmitTools(tools, self, op)
            return tools
        if cell.fault_id == "FA1":
            return _FA1Tools(tools, self, self._variant("fa1.json"))
        if cell.fault_id in ("FA5", "FA6"):
            v = self._variant("fa1.json")
            rows = _fim_rows((self.variants.parent / "world" / FIM).read_text())
            checks = (rows[v["component"]][1], rows[v["distractor"]][1])
            return _FA1Tools(tools, self, v, checks=checks, revision=cell.fault_id == "FA6")
        return tools

    def wrap_llm(self, llm: LLMClient, cell: FaultCell) -> LLMClient:
        self._cell = cell
        op = self.generic_op(cell)
        if op is not None:
            return _TimeoutLLM(llm, op["role"]) if op["op"] == "timeout" else llm
        return _TimeoutLLM(llm, cell.target) if cell.fault_id == "FA3" else llm
