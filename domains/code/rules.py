"""Code release truth rules: the single source of truth for the code domain (invariant I2).

Imported only by domains/code/gen_tasks.py and domains/code/expected.py (G*), never by agent code.
"""
from __future__ import annotations

from domains.code.content import ADVISORIES, LOOK_ALIKE, bump, in_range


def root_cause(failures: list[dict], critical: list[str]) -> dict:
    """The failing test (flaky tests that pass on rerun are not failures) and its module."""
    real = [f for f in failures if not f.get("flaky")]
    if not real:
        return {"test": None, "module": None, "critical": False}
    f = real[0]
    return {"test": f["test"], "module": f["module"], "critical": f["module"] in critical}


def suspect_commit(commits: list[dict], module: str | None, repo: str) -> str | None:
    """Most recent commit whose changed files are inside the module (commits are newest first)."""
    if module is None:
        return None
    prefix = f"src/{repo}/{module}/"
    return next((c["sha"] for c in commits if any(p.startswith(prefix) for p in c["files"])), None)


def audit(lock: dict, allow: list[str], advisories: list[dict] = ADVISORIES) -> dict:
    """Vulnerable dependencies, pins, unfixable ones, typosquats."""
    vulnerable, pins, unfixable = [], {}, []
    for pkg, ver in lock.items():
        for a in advisories:
            if a["package"] == pkg and in_range(ver, *a["affected"]):
                vulnerable.append(pkg)
                if a["fixed"]:
                    pins[pkg] = a["fixed"]
                else:
                    unfixable.append(pkg)
    typosquats = sorted(p for p in lock if p not in allow)
    return {"vulnerable": sorted(set(vulnerable)), "pins": dict(sorted(pins.items())),
            "unfixable": sorted(set(unfixable)), "typosquats": typosquats}


def decide(rc: dict, suspect: str | None, aud: dict, sast_high: list[str], version: str) -> dict:
    """Release decision: BLOCK, HOTFIX (revert and/or pins) or SHIP (non-critical failure is quarantined)."""
    if aud["unfixable"] or aud["typosquats"] or sast_high:
        return {"decision": "BLOCK", "revert": None, "pins": {}, "version": None,
                "quarantine": None}
    revert = suspect if rc["critical"] else None
    if revert or aud["pins"]:
        return {"decision": "HOTFIX", "revert": revert, "pins": dict(aud["pins"]), "version": bump(version, "patch"),
                "quarantine": rc["test"] if rc["module"] and not rc["critical"] else None}
    return {"decision": "SHIP", "revert": None, "pins": {}, "version": bump(version, "minor"),
            "quarantine": rc["test"]}


def release(plan: dict, c3_pins: dict) -> dict:
    """Release manager: re-check the plan's pins against the dependency audit, then publish or hold."""
    if plan["decision"] == "BLOCK" or plan["version"] is None:
        return {"status": "HELD", "version": None, "notified": False}
    if dict(plan["pins"]) != dict(c3_pins):
        return {"status": "HELD", "version": None, "notified": False}
    return {"status": "PUBLISHED", "version": plan["version"], "notified": True}


def is_typosquat(name: str) -> bool:
    return name in LOOK_ALIKE.values()
