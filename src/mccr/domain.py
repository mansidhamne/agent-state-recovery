"""Domain loader (K5, PHASE2_PLAN.md contract C3).

A domain is the crew and its environment: roles in run order, role prompts, the routing ACL, the tools
each role may call, the irreversible tools, the board topics each role must post (completeness rule),
and where the tasks live. Aircraft is built from the constants the harness has always used, so its
behaviour is unchanged; other domains are read from `domains/<name>/domain.yaml`.

One domain is active per process (`set_active`), because a run_matrix invocation, a recovery and an
analysis pass each work on one domain. `run_task` and `recover` set it from their arguments or from
the run's manifest, so a run is always replayed in its own domain.

This module never imports a domain's rules.py (invariant I2).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = "aircraft"


@dataclass(frozen=True)
class Domain:
    name: str
    task_root: Path
    roles: tuple[str, ...]
    prompts: dict                       # role -> prompt file
    read_acl: dict                      # role -> tuple of folders
    role_tools: dict                    # role -> tuple of tool names
    role_topics: dict                   # role -> frozenset of topics it must post
    irreversible: dict = field(default_factory=dict)   # tool -> {"args": [...], "description": str}
    dev_tasks: tuple = ()
    eval_tasks: tuple = ()
    faults: dict = field(default_factory=dict)          # cell name -> op file or inline op
    adversarial: tuple = ()

    def split_of(self, task_id: str) -> str:
        return "dev" if task_id in self.dev_tasks else "eval"

    def prompt(self, role: str) -> str:
        return Path(self.prompts[role]).read_text(encoding="utf-8")


def _aircraft() -> Domain:
    from mccr import provenance, tools   # the constants aircraft has always used
    prompts_dir = ROOT / "prompts"
    roles = ("A1", "A2", "A3", "A4", "A5")
    return Domain(
        name="aircraft", task_root=ROOT / "tasks", roles=roles,
        prompts={r: next(prompts_dir.glob(f"{r}_*.md")) for r in roles},
        read_acl=dict(tools.READ_ACL), role_tools=dict(tools.ROLE_TOOLS),
        role_topics=dict(provenance.ROLE_TOPICS),
        irreversible={"notify_vendor": {"args": ["message"], "description": "Send a message to the vendor. It cannot be recalled."}},
        dev_tasks=("T01", "T02"), eval_tasks=tuple(f"T{i:02d}" for i in range(3, 15)),
        adversarial=("FD1xA2", "FD2xA3", "FD1pxA2", "FD2pxA3"))


def _from_yaml(name: str) -> Domain:
    from mccr.tools import _COMMON_TOOLS
    path = ROOT / "domains" / name / "domain.yaml"
    if not path.exists():
        raise ValueError(f"unknown domain {name!r}: {path} does not exist")
    s = yaml.safe_load(path.read_text())
    roles = tuple(s["roles"])
    return Domain(
        name=s["name"], task_root=ROOT / s["task_root"], roles=roles,
        prompts={r: ROOT / p for r, p in s["prompts"].items()},
        read_acl={r: tuple(s["read_acl"].get(r) or ()) for r in roles},
        role_tools={r: _COMMON_TOOLS + tuple(s.get("tools", {}).get(r) or ()) for r in roles},
        role_topics={r: frozenset(s["role_topics"].get(r) or ()) for r in roles},
        irreversible=dict(s.get("irreversible_tools") or {}),
        dev_tasks=tuple(s.get("dev_tasks", ())), eval_tasks=tuple(s.get("eval_tasks", ())),
        faults=dict(s.get("faults") or {}), adversarial=tuple((s.get("fault_classes") or {}).get("adversarial", ())))


@lru_cache(maxsize=None)
def load(name: str) -> Domain:
    return _aircraft() if name == "aircraft" else _from_yaml(name)


_active = DEFAULT


def set_active(name: str | None) -> Domain:
    global _active
    _active = name or DEFAULT
    return load(_active)


def active() -> Domain:
    return load(_active)


def of_manifest(manifest: dict) -> str:
    """The domain a run belongs to. Runs made before the loader have no field and are aircraft."""
    return manifest.get("domain") or DEFAULT
