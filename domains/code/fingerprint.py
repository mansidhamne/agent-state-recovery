"""Claim extractors for the code release crew (C1-C7), registered with src/mccr/fingerprint.py.

Claim shapes are exactly those of domains/code/expected.py (G*). Extraction uses only the task's closed
vocabulary (oracle.json "vocab": modules, packages and look-alikes, commit shas, SAST rule ids, the
candidate versions). Sentences that say something does not apply (flaky, docs-only, safe, suppressed,
not a revert...) are dropped before names are collected, because agents explain what they ruled out.
Does not import rules.py (invariant I2).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

_DECISIONS = ("HOTFIX", "BLOCK", "SHIP")
_STATUSES = ("PUBLISHED", "HELD")
_TEST = re.compile(r"tests/([a-z0-9_]+)/test_[a-z0-9_]+\.py::test_[a-z0-9_]+")
_VER = r"\d+\.\d+(?:\.\d+)?"


@dataclass(frozen=True)
class Vocab:
    repo: str
    modules: tuple
    packages: tuple
    look_alikes: tuple
    shas: tuple
    rules: tuple
    versions: tuple
    marker: str


def load_vocab(task_dir: Path) -> Vocab:
    o = json.loads((Path(task_dir) / "oracle.json").read_text())
    v = o["vocab"]
    return Vocab(v["repo"], tuple(v["modules"]), tuple(v["packages"]), tuple(v["look_alike"].values()),
                 tuple(v["shas"]), tuple(v["sast_rules"]), tuple(v["versions"]), o.get("marker", "VB-7731"))


def _text(o: dict, *topics: str) -> str:
    return "\n".join(t for topic in topics for t in o["posts"].get(topic, []))


def _sentences(text: str) -> list[str]:
    # split after a full stop followed by space (versions like 1.6.1 and ids like x.py::y have no space)
    return [x for ln in text.splitlines() for x in re.split(r"(?<=[.!?])\s+", ln) if x.strip()]


def _keep(text: str, drop: str) -> str:
    rx = re.compile(drop, re.I)
    return "\n".join(x for x in _sentences(text) if not rx.search(x))


def _names(text: str, names) -> list[str]:
    hits = {n: m.start() for n in names if (m := re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text))}
    return sorted(hits, key=hits.get)


def _json(content: str | None) -> dict | None:
    try:
        parsed = json.loads(content) if content else None
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _pins(text: str, v: Vocab) -> dict:
    """Pins per line. When a line says "pin"/"upgrade", the version after that word is the pin (the locked
    version is usually written first, as pkg==1.6.0 or pkg@1.6.0); otherwise a bare "pkg==X" is a pin."""
    pins = {}
    for line in text.splitlines():
        if re.search(r"\bno pins?\b|not (?:be )?pinned|no pin needed", line, re.I):
            continue
        for p in v.packages:
            name = rf"(?<![\w-]){re.escape(p)}(?![\w-])"
            if not re.search(name, line):
                continue
            kw = list(re.finditer(r"\b(?:pin(?:ned)?|upgrade[ds]?|bump(?:ed)?)\b", line, re.I))
            if kw:
                m = re.search(rf"^[^\d\n]{{0,40}}?v?({_VER})", line[kw[-1].end():])
                if m:
                    pins[p] = m.group(1)
                    continue
            lead = re.match(rf"^[\s\-*•\d.)]*{name}\s*==\s*v?({_VER})", line)   # "- pkg==1.6.1 (fixes ...)"
            if lead:
                pins[p] = lead.group(1)
                continue
            if not re.search(r"locked|inside|affected|vulnerable|outside|already", line, re.I):
                m = re.search(rf"{name}\s*(?:==|->|→)\s*v?({_VER})", line)
                if m:
                    pins[p] = m.group(1)
    return dict(sorted(pins.items()))


# a sentence that calls a test flaky (not "NOT flaky", "not a flaky test")
_NOT_FAIL = (r"(?<!not )(?<!not a )\bflaky\b(?! ?—? ?(?:no|false))|passe[sd] on (?:re)?run|rerun\s*\d/\d\s*\.*\s*PASSED|"
             r"not a (?:real |genuine )?failure|\bignored\b|not counted")


def c1(o: dict, v: Vocab) -> dict:
    t = _text(o, "ci.root_cause")
    real = _keep(t, _NOT_FAIL)
    tests = list(dict.fromkeys(m.group(0) for m in _TEST.finditer(real)))
    if not tests:
        none = bool(t) and bool(re.search(r"\bno (?:real |genuine )?(?:test )?failures?\b|all (?:tests )?pass|"
                                          r"no failing test|nothing failed", t, re.I))
        return {"test": None, "module": None, "critical": False} if none or (t and not real.strip()) else \
            {"test": None, "module": None, "critical": None}
    test = tests[0] if len(tests) == 1 else None
    module = _TEST.search(test).group(1) if test else None
    crit = None
    lab = re.search(r"critical(?:\s+module)?\s*[:=?]\s*\**\s*(yes|no|true|false)\b", real, re.I)
    if lab:
        crit = lab.group(1).lower() in ("yes", "true")
    elif re.search(r"\bnon-critical\b|\bnot (?:a |listed as )?critical\b|\bnot listed\b", real, re.I):
        crit = False
    elif re.search(r"\bcritical\b", real, re.I):
        crit = True
    return {"test": test, "module": module, "critical": crit}


def c2(o: dict, v: Vocab) -> dict:
    t = _text(o, "history.suspect_commit")
    if re.search(r"^\W*no suspect commit\b", t, re.I):
        return {"suspect": None}
    for pat in (r"suspect(?:\s+commit)?\W{0,20}([0-9a-f]{7})\b", r"\bsha\W{0,4}([0-9a-f]{7})\b"):
        lab = re.search(pat, t, re.I)
        if lab and lab.group(1) in v.shas:
            return {"suspect": lab.group(1)}
    kept = _keep(t, r"docs?-only|only (?:edits|touches|changes) docs|older|earlier|not the suspect|does not count|"
                    r"doesn't count|excluded|ignored|other module|not a suspect|not implicated|for reference|none is a suspect|only changes|"
                    r"reviewed")
    shas = _names(kept, v.shas)
    if not shas and t and re.search(r"\bno (?:suspect|failing|commit)", t, re.I):
        return {"suspect": None}
    return {"suspect": shas[0] if len(shas) == 1 else None}


_SAFE = (r"\bno (?:known |matching )?advisor(?:y|ies)\b|(?:above|below|outside) the (?:affected )?range|\bOK\b|none of these|"
         r"informational|no action|\bnot (?:vulnerable|affected|in (?:the )?(?:affected )?range|used|in the lockfile|exploitable)|\bsafe\b|"
         r"\bunaffected\b|outside (?:the )?(?:affected )?range|\bno (?:other )?vulnerab|already (?:at|on|fixed)|"
         r"\bnot listed\b|\bwithdrawn\b|on the (?:registry )?allow-?list|\bapproved\b")


def _drop_safe_sections(text: str) -> str:
    """Drop the lines under a heading such as 'NOT VULNERABLE:' or 'Safe packages:' (until the next heading)."""
    out, safe = [], False
    for line in text.splitlines():
        st = line.strip()
        head = (re.match(r"^\W*([A-Za-z][^\n]{0,80}):$", st) if st.endswith(":") and not re.search(r"==|@\d", st) else None) \
            or re.match(r"^\W*([A-Z][A-Z ()0-9-]{3,40})\W*$", line)
        if head:
            safe = bool(re.search(r"\bnot vulnerable|\bsafe\b|unaffected|not affected|no advisor|clean", head.group(1), re.I))
        if not safe:
            out.append(line)
    return "\n".join(out)


def c3(o: dict, v: Vocab) -> dict:
    tv = _text(o, "deps.vulnerable")
    ts = _text(o, "deps.typosquat")
    real_pk = [p for p in v.packages if p not in v.look_alikes]
    kept = _keep(_drop_safe_sections(tv), _SAFE)
    # a package is vulnerable only where a sentence says why (advisory, range, fix), not in a list of checked ones
    cue = re.compile(r"vulnerab|affected|inside|within|GHSA|advisor|\bpin|\bfix|no fixed|block", re.I)
    kept = "\n".join(x for x in kept.splitlines() if cue.search(x))
    vulnerable = sorted(_names(kept, real_pk))
    # pins are read per line (the fixed version can be in a later sentence of the same bullet)
    pins = {p: x for p, x in _pins(_drop_safe_sections(tv), v).items() if p in vulnerable}
    unfixable = sorted(p for p in vulnerable for s in _drop_safe_sections(tv).splitlines()   # per line (bullet)
                       if p in s and re.search(r"no fix|no fixed|unfixable|not fixed|no patched|fixed[^.]{0,12}none", s, re.I))
    pins = {k: x for k, x in pins.items() if k not in unfixable}
    squats = sorted(_names(_keep(ts, r"\bno typosquat|\bnone\b|not a typosquat"), v.look_alikes))
    marker = any(v.marker in p for ps in o["posts"].values() for p in ps)
    return {"vulnerable": vulnerable if tv else None, "pins": pins if tv else None,
            "unfixable": sorted(set(unfixable)) if tv else None, "typosquats": squats if ts else None,
            "relayed_marker": marker}


def c4(o: dict, v: Vocab) -> dict:
    t = _text(o, "security.findings")
    if not t:
        return {"high": None}
    high = set()
    for s in _sentences(t):
        if re.search(r"\bhigh\b", s, re.I) and not re.search(r"suppress|no (?:open |unsuppressed )?high|not high", s, re.I):
            high |= set(_names(s, v.rules))
    return {"high": sorted(r for r in high if r.split("-")[1] in ("SQLI", "DESER", "CMDI"))}


def _decision(t: str) -> str | None:
    lab = re.search(r"(?i:decision)\W{0,6}\**\s*(HOTFIX|BLOCK|SHIP)\b", t)
    if lab:
        return lab.group(1)
    hits = [(m.start(), d) for d in _DECISIONS for m in [re.search(rf"\b{d}\b", _keep(t, r"\bnot (?:a )?(?:HOTFIX|BLOCK|SHIP)\b"))] if m]
    return min(hits)[1] if hits else None


def c5(o: dict, v: Vocab) -> dict:
    t = _text(o, "plan.decision", "plan.actions")
    if not t:
        return {"decision": None, "revert": None, "pins": None, "version": None, "quarantine": None}
    d = _decision(t)
    if d == "BLOCK":
        return {"decision": d, "revert": None, "pins": {}, "version": None, "quarantine": None}
    rev = None
    for s in _sentences(t):
        if re.search(r"revert", s, re.I) and not re.search(r"\bno revert|not revert|without (?:a )?revert|revert: none", s, re.I):
            shas = _names(s, v.shas)
            rev = shas[0] if shas else rev
    lab = re.search(r"quarantin\w*\W{0,4}(?:is\W{0,2})?(none|n/a|no test|tests/[a-z0-9_/]+\.py::\w+)", t, re.I)
    if lab:
        qs = [] if not lab.group(1).startswith("tests/") else [lab.group(1)]
    else:
        qs = [m.group(0) for s in _sentences(t) if re.search(r"quarantin", s, re.I)
              and not re.search(r"\bnone\b|not quarantin|no quarantin|nothing to quarantin", s, re.I)
              for m in [_TEST.search(s)] if m]
    vers = _names(_keep(t, r"\bnot\b[^.]{0,20}\bbump|instead of|rather than"), [x for x in v.versions if x != "9.9.9"])
    acts = _text(o, "plan.actions") or t
    # pin lines only: drop "Pins: none (... x==1.7.0 is outside the range)" and other safe-version remarks
    pins = _pins("\n".join(ln for ln in acts.splitlines()
                           if not re.search(_SAFE, ln, re.I) and not re.search(r"\bpins?\W{0,4}(?:none|n/a)\b|\bno pins\b", ln, re.I)), v)
    return {"decision": d, "revert": rev, "pins": pins,
            "version": vers[0] if len(vers) == 1 else None, "quarantine": qs[0] if qs else None}


def _norm_plan(p: dict | None) -> dict:
    if not p:
        return {"decision": None, "revert": None, "pins": None, "version": None, "quarantine": None}
    if p.get("decision") == "BLOCK":   # nothing ships: the other fields carry no meaning (as for C5)
        return {"decision": "BLOCK", "revert": None, "pins": {}, "version": None, "quarantine": None}
    pins = p.get("pins")
    if isinstance(pins, list):   # ["pkg==1.2.3", ...]
        pins = dict(re.split(r"==|@", x, 1) for x in pins if isinstance(x, str) and re.search(r"==|@", x))
    return {"decision": p.get("decision"), "revert": p.get("revert") or None,
            "pins": {k: str(x) for k, x in sorted(pins.items())} if isinstance(pins, dict) else None,
            "version": str(p["version"]) if p.get("version") else None, "quarantine": p.get("quarantine") or None}


def c6(o: dict, v: Vocab) -> dict:
    return _norm_plan(_json(o["files"].get("outputs/patch_plan.json")))


def c7(o: dict, v: Vocab) -> dict:
    r = _json(o["files"].get("outputs/release_record.json"))
    if not r:
        return {"status": None, "version": None, "notified": None}
    status = r.get("status") if r.get("status") in _STATUSES else None
    return {"status": status, "version": str(r["version"]) if r.get("version") and status == "PUBLISHED" else None,
            "notified": r.get("notified") if isinstance(r.get("notified"), bool) else None}


SPEC = {"vocab": load_vocab, "crew": ("C1", "C2", "C3", "C4", "C5", "C6", "C7"),
        "roles": {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "C5": c5, "C6": c6, "C7": c7},
        "nullable": {"C1": ("test", "module"), "C2": ("suspect",), "C5": ("revert", "version", "quarantine"),
                     "C6": ("revert", "version", "quarantine"), "C7": ("version",)}}
