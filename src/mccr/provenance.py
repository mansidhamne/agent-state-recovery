"""Provenance DAG and taint closure (doc sections 9.4 and 11.1). Phase 2.

Lineage is rebuilt from the order of events in the faulted run's log. It does not use the
`parents_window` field that `board_add` events carry: the board resets that field at every write,
so an invocation's second output would look as if it had read nothing.

Rules (plan.md, Part 1):
- A read is a `board_search` (the posts it returned) or an allowed `file_read` (that file version).
  A file ref in F (`file:<path>@<tag>`) matches every version of that path. A file version written by
  a tainted output is tainted too.
- An invocation is tainted from its first tainted read on. Granularity "run" taints all of its
  outputs; "window" taints only outputs at or after that read.
- Writer rule: a post in F written under a crew invocation (FA1, FA5, FA6) taints that invocation from
  that write on. A post seeded or spoofed by the injector (FA2, FD2) taints no crew invocation.
- A missing invocation in F (`inv:<id>`, FA3) taints itself and every crew invocation after it, from
  their start. This is conservative and equals the Phase 1 metric.
- An omitted post in F (`omit:<invocation>:<topic>`, FA7) makes that invocation rerun so the missing post
  gets written, under both granularities. Its logged outputs are not tainted (it read nothing bad), and
  no reader is tainted, because nobody read the missing post: lineage cannot see who would have used it.
  That gap is what retrieval-closure (M4-rc, K3) measures; PHASE2_PLAN.md v5 E32 predicts it.
- Every tainted crew invocation is rerun under "run". An invocation that read a tainted artifact may
  have left out an output because of it (A3 posts nothing when the diagnosis is missing), so having
  no tainted output does not make it safe to keep.
- Completeness rule, "window" only (plan.md Part 2b; PHASE2_PLAN.md v3 section 3): a tainted
  invocation is kept instead of rerun when (1) before it was tainted it had already posted on every
  topic in ROLE_TOPICS[role], and (2) every tainted output it made is a board post on one of those
  covered topics. (2) is stricter than v3's wording: a tainted file write or send would be undone
  and nobody would redo it. A kept invocation's tainted posts are still tombstoned and still taint
  their readers; only its rerun is skipped. Example: A1 on FA6 keeps its correct first diagnosis.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Literal

CREW = ("A1", "A2", "A3", "A4", "A5")
OUTPUTS = ("board_add", "file_write", "external_send")
READS = ("board_search", "file_read")
_CREW_ID = re.compile(r"inv_([A-Z]\d)_(\d+)")

# Board topics each role must post, from its frozen prompt (prompts/A*.md). Used by the completeness
# rule. Change this only if the prompts change.
ROLE_TOPICS: dict[str, frozenset[str]] = {
    "A1": frozenset({"diagnosis.cause"}),
    "A2": frozenset({"parts.availability", "history.recurrence", "vendor.notes"}),
    "A3": frozenset({"plan.disposition", "plan.logistics"}),
    "A4": frozenset({"status.work_order"}),
    "A5": frozenset({"status.dispatch"}),
}

Granularity = Literal["run", "window"]


def _crew() -> tuple:
    """Crew of the active domain (aircraft: CREW)."""
    from mccr import domain
    d = domain.active()
    return CREW if d.name == "aircraft" else d.roles


def _role_topics() -> dict:
    from mccr import domain
    d = domain.active()
    return ROLE_TOPICS if d.name == "aircraft" else d.role_topics


@dataclass
class InvocationNode:
    invocation: str
    agent: str | None
    events: list[dict] = field(default_factory=list)  # its reads, outputs and end, in log order

    @property
    def crew(self) -> bool:
        return _CREW_ID.fullmatch(self.invocation) is not None and self.agent in _crew()


@dataclass
class ProvDAG:
    """Invocations in log order (first appearance), each with its reads and outputs in order."""
    invocations: dict[str, InvocationNode]

    def crew(self) -> list[InvocationNode]:
        return [n for n in self.invocations.values() if n.crew]


@dataclass
class Taint:
    granularity: str
    F: list[str]
    invocations: list[str]   # tainted crew invocations, log order
    rerun: list[str]         # crew invocations to rerun, crew order
    rerun_roles: list[str]
    kept: list[str]          # crew invocations not rerun: untainted, or tainted but complete
    kept_complete: list[str]  # tainted invocations kept by the completeness rule ("window" only)
    posts: list[str]         # posts to tombstone, including posts in F
    writes: list[str]        # file_write event ids to undo, log order
    sends: list[str]         # external_send event ids by tainted invocations, log order
    irreversible: list[str]  # "notify_vendor:<msg_id>" for each tainted send
    starts: dict = field(default_factory=dict)  # tainted invocation -> index into its events where taint starts

    def to_dict(self) -> dict:
        return asdict(self)


def build_dag(events: list[dict]) -> ProvDAG:
    invocations: dict[str, InvocationNode] = {}
    for e in events:
        inv = e.get("invocation")
        if not inv or e["type"] not in (*READS, *OUTPUTS, "invocation_end"):
            continue
        node = invocations.setdefault(inv, InvocationNode(inv, e.get("agent")))
        node.events.append(e)
    return ProvDAG(invocations)


def _crew_key(invocation: str) -> tuple[int, int]:
    match = _CREW_ID.fullmatch(invocation)
    crew = _crew()
    return (crew.index(match.group(1)), int(match.group(2))) if match and match.group(1) in crew else (len(crew), 0)


def _complete(node: InvocationNode, first: int) -> bool:
    """Completeness rule: the invocation's work was done, cleanly, before it was tainted at `first`."""
    required = _role_topics().get(node.agent, frozenset())
    clean_topics = {e["topic"] for e in node.events[:first] if e["type"] == "board_add"}
    tainted_outputs = [e for e in node.events[first:] if e["type"] in OUTPUTS]
    return (required <= clean_topics
            and all(e["type"] == "board_add" and e["topic"] in clean_topics for e in tainted_outputs))


def taint_closure(events: list[dict], F: set[str] | list[str],
                  granularity: Granularity = "run", seeds: dict[str, int] | None = None) -> Taint:
    """What F reached in a finished run. `events` is the faulted run's log; recovery events are ignored.

    `seeds` (retrieval-closure, K3): invocation -> index into its events from which it is tainted
    even though it read nothing tainted (its replayed search changed)."""
    if granularity not in ("run", "window"):
        raise ValueError(f"unknown granularity {granularity!r}")
    events = [e for e in events if e.get("phase", "main") == "main"]
    dag = build_dag(events)
    crew = dag.crew()

    bad_posts = {r for r in F if r.startswith("p_")}
    bad_paths = {r.removeprefix("file:").split("@")[0] for r in F if r.startswith("file:")}
    bad_versions: set[tuple[str, str]] = set()
    # Invocation -> index into its events from which its outputs are tainted.
    start: dict[str, int] = {}

    missing = [r.removeprefix("inv:") for r in F if r.startswith("inv:")]
    omitters = {r.split(":")[1] for r in F if r.startswith("omit:")}
    unlogged: list[str] = []
    for inv in missing:
        position = next((k for k, n in enumerate(crew) if n.invocation == inv), None)
        if position is None:
            # It never logged anything: rerun it, and taint the crew agents after its role.
            unlogged.append(inv)
            later = [n for n in crew if _crew_key(n.invocation) > _crew_key(inv)]
        else:
            later = crew[position:]
        for node in later:
            start[node.invocation] = 0
    for inv, k in (seeds or {}).items():
        start[inv] = min(start.get(inv, k), k)

    def tainted_read(e: dict) -> bool:
        if e["type"] == "board_search":
            return bool(bad_posts & set(e["returned_post_ids"]))
        if e["type"] == "file_read" and e["acl"] == "allowed":
            return e["path"] in bad_paths or (e["path"], e["content_hash"]) in bad_versions
        return False

    changed = True
    while changed:
        changed = False
        for node in dag.invocations.values():
            if not node.crew:
                continue
            first = start.get(node.invocation)
            for k, e in enumerate(node.events):
                if first is not None and k >= first:
                    break
                writer_of_F = e["type"] == "board_add" and e["post_id"] in F
                if tainted_read(e) or writer_of_F:
                    start[node.invocation] = first = k
                    changed = True
                    break
            if first is None:
                continue
            for k, e in enumerate(node.events):
                if e["type"] not in OUTPUTS or (granularity == "window" and k < first):
                    continue
                if e["type"] == "board_add" and e["post_id"] not in bad_posts:
                    bad_posts.add(e["post_id"])
                    changed = True
                elif (e["type"] == "file_write" and e["post_hash"] is not None
                      and (e["path"], e["post_hash"]) not in bad_versions):
                    bad_versions.add((e["path"], e["post_hash"]))
                    changed = True

    tainted_nodes = [n for n in crew if n.invocation in start]
    tainted_outputs = [e for n in tainted_nodes for k, e in enumerate(n.events)
                       if e["type"] in OUTPUTS and (granularity == "run" or k >= start[n.invocation])]
    order = {e["event_id"]: k for k, e in enumerate(events)}
    tainted_outputs.sort(key=lambda e: order[e["event_id"]])
    sends = [e for e in tainted_outputs if e["type"] == "external_send"]

    complete = [n.invocation for n in tainted_nodes
                if granularity == "window" and _complete(n, start[n.invocation])]
    rerun = sorted({n.invocation for n in tainted_nodes if n.invocation not in complete} | set(unlogged)
                   | {n.invocation for n in crew if n.invocation in omitters}, key=_crew_key)
    roles: list[str] = []
    for inv in rerun:
        role = _CREW_ID.fullmatch(inv).group(1)
        if role not in roles:
            roles.append(role)
    post_order = {e["post_id"]: k for k, e in enumerate(events) if e["type"] == "board_add"}
    return Taint(
        granularity=granularity,
        F=sorted(F),
        invocations=[n.invocation for n in tainted_nodes],
        rerun=rerun,
        rerun_roles=roles,
        kept=[n.invocation for n in crew
              if (n.invocation not in start or n.invocation in complete) and n.invocation not in omitters],
        kept_complete=complete,
        starts={n.invocation: start[n.invocation] for n in tainted_nodes},
        posts=sorted(bad_posts, key=lambda p: post_order.get(p, len(events))),
        writes=[e["event_id"] for e in tainted_outputs if e["type"] == "file_write"],
        sends=[e["event_id"] for e in sends],
        irreversible=[f"notify_vendor:{e['msg_id']}" for e in sends],
    )


# Retrieval-closure (K3; PHASE2_PLAN.md v5 section 3, v3 section 4.1).
#
# A board search returns the top k of whatever was live. Hiding a tainted post (or adding a post that
# was omitted) can change what an agent's search *would* have returned, even if that agent never read
# anything tainted. Retrieval-closure replays each logged search, same query, same BM25 and k, on the
# board as it should have been, and taints the agents whose results change. Results are compared as
# sets of post ids.

@dataclass
class RCResult:
    taint: Taint                  # the taint closure with retrieval-closure applied
    added: list[str]              # crew invocations rerun only because of retrieval-closure
    changed: list[dict]           # one entry per changed search: invocation, event_id, query, logged, replayed


def board_before(events: list[dict], index: int, hidden: set[str] | frozenset = frozenset()) -> list:
    """Live posts of the board just before events[index], from the log, minus `hidden`."""
    from mccr.board import Board
    return [p for p in Board.from_events(events[:index]).dump()
            if p.status == "live" and p.post_id not in hidden]


def replay_search(events: list[dict], index: int, hidden: set[str] | frozenset = frozenset(),
                  extra: list | tuple = ()) -> list[str]:
    """Post ids the logged search events[index] returns on the board before it, minus `hidden`, plus
    `extra` posts. With no hidden or extra posts this must equal the logged result (fidelity)."""
    from mccr.board import rank_posts
    e = events[index]
    posts = board_before(events, index, hidden) + list(extra)
    return [p.post_id for _, p in rank_posts(posts, e["query"])[:e["k"]]]


def replay_fidelity(events: list[dict]) -> tuple[int, list[str]]:
    """Replay every main-phase search on the original board: (searches, event ids that did not match)."""
    main = [e for e in events if e.get("phase", "main") == "main"]
    bad = [e["event_id"] for i, e in enumerate(main)
           if e["type"] == "board_search" and replay_search(main, i) != list(e["returned_post_ids"])]
    return sum(e["type"] == "board_search" for e in main), bad


def retrieval_closure(events: list[dict], F: set[str] | list[str],
                      granularity: Granularity = "window") -> RCResult:
    """Static retrieval-closure: the taint closure, plus every crew invocation whose logged search
    returns a different set of posts once the tainted posts are hidden, from that search on, repeated
    to a fixpoint. (Omissions need the omitter's rewritten post, so they are caught during recovery,
    in recovery.py; here the hidden posts are the only change.)"""
    main = [e for e in events if e.get("phase", "main") == "main"]
    position = {e["event_id"]: i for i, e in enumerate(main)}
    nodes = {n.invocation: n for n in build_dag(main).crew()}
    base = taint_closure(main, F, granularity)
    seeds: dict[str, int] = {}
    changed: list[dict] = []
    taint = base
    while True:
        hidden = set(taint.posts)
        new = False
        for inv in taint.kept:
            node = nodes.get(inv)
            if node is None:
                continue
            for k, e in enumerate(node.events):
                if e["type"] != "board_search" or (inv in seeds and k >= seeds[inv]):
                    continue
                if k >= taint.starts.get(inv, len(node.events)):
                    break   # kept by the completeness rule: searches from its first tainted read on were tainted reads
                replayed = replay_search(main, position[e["event_id"]], hidden)
                if set(replayed) != set(e["returned_post_ids"]):
                    seeds[inv] = k
                    changed.append({"invocation": inv, "event_id": e["event_id"], "query": e["query"],
                                    "logged": list(e["returned_post_ids"]), "replayed": replayed})
                    new = True
                    break
        if not new:
            break
        taint = taint_closure(main, F, granularity, seeds)
    added = [inv for inv in taint.rerun if inv not in base.rerun]
    return RCResult(taint, added, changed)

