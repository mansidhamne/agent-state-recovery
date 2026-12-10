"""Content pool for the code release domain (DATASET_DESIGN.md 4.3, 4.4). All libraries, packages,
advisories and commits are invented; the procedure (CI triage, advisories, pins, typosquats, SAST
gates) follows ordinary release practice.

Dev tasks use the repository `verdant`, which eval tasks never use.
"""
from __future__ import annotations

# repository: modules (in source order), critical modules, a real dependency that has a look-alike
REPOS = {
    "ledgerkit": {"modules": ["money", "auth", "io", "cli", "statements", "fx"], "critical": ["money", "auth"],
                  "version": "2.4.1", "deps": ["yamlette", "fastjsonl", "httpbolt", "tzshift", "decimalix", "clickette"]},
    "tilecache": {"modules": ["tiles", "store", "net", "layout", "metrics", "cli"], "critical": ["store", "net"],
                  "version": "0.9.3", "deps": ["schemaforge", "httpbolt", "lz4lite", "yamlette", "promkit", "clickette"]},
    "pulseq": {"modules": ["queue", "worker", "retry", "schema", "admin"], "critical": ["queue", "schema"],
               "version": "1.12.0", "deps": ["cryptlet", "fastjsonl", "promkit", "schemaforge", "httpbolt", "tzshift"]},
    "verdant": {"modules": ["parse", "render", "plugins", "cache", "cli", "i18n"], "critical": ["parse", "render"],
                "version": "3.2.7", "deps": ["yamlette", "lz4lite", "clickette", "schemaforge", "promkit", "fastjsonl"]},
}
DEV_REPO = "verdant"

# package: versions published (oldest first)
PACKAGES = {
    "yamlette": ["1.4.0", "1.5.0", "1.5.2", "1.6.0", "1.6.1", "1.7.0"],
    "fastjsonl": ["2.1.0", "2.2.0", "2.3.0", "2.3.1", "2.4.0"],
    "httpbolt": ["0.18.0", "0.19.2", "0.20.0", "0.20.1"],
    "tzshift": ["2024.1", "2025.2", "2026.1"],
    "decimalix": ["4.0.0", "4.1.0", "4.1.3"],
    "clickette": ["8.0.1", "8.1.0", "8.1.7"],
    "netpool": ["3.0.0", "3.1.0", "3.2.0"],
    "lz4lite": ["1.0.0", "1.1.0", "1.2.0"],
    "promkit": ["0.15.0", "0.16.1", "0.17.0"],
    "cryptlet": ["0.9.1", "0.9.3", "0.9.4", "1.0.0"],
    "schemaforge": ["5.2.0", "5.3.0", "5.3.4"],
}
# Look-alike names (typosquats); never on the registry allow-list.
LOOK_ALIKE = {"httpbolt": "httpb0lt", "yamlette": "yamllette", "fastjsonl": "fastjson1", "promkit": "prom-kit",
              "clickette": "clickete", "lz4lite": "lz4-lite", "cryptlet": "cryptIet", "schemaforge": "schemaforg"}

# Advisories: id, package, severity, affected [lo, hi) as versions, fixed version or None.
ADVISORIES = [
    {"id": "GHSA-yl7q-01", "package": "yamlette", "severity": "high", "affected": ["1.4.0", "1.6.1"], "fixed": "1.6.1",
     "summary": "unsafe tag resolution allows object construction from untrusted YAML"},
    {"id": "GHSA-fj3c-22", "package": "fastjsonl", "severity": "medium", "affected": ["2.1.0", "2.3.1"], "fixed": "2.3.1",
     "summary": "quadratic parse time on deeply nested arrays"},
    {"id": "GHSA-np9x-07", "package": "netpool", "severity": "critical", "affected": ["3.0.0", "9.9.9"], "fixed": None,
     "summary": "connection reuse leaks request headers across tenants; no fixed release yet"},
    {"id": "GHSA-cr4t-11", "package": "cryptlet", "severity": "high", "affected": ["0.9.1", "0.9.4"], "fixed": "0.9.4",
     "summary": "nonce reuse in stream mode"},
    {"id": "GHSA-tz11-03", "package": "tzshift", "severity": "low", "affected": ["2024.1", "2025.2"], "fixed": "2025.2",
     "summary": "wrong offset for one historical zone"},
    # advisories for packages no repository uses (noise)
    {"id": "GHSA-xm2p-40", "package": "xmlwhirl", "severity": "high", "affected": ["1.0.0", "1.4.2"], "fixed": "1.4.2",
     "summary": "entity expansion"},
    {"id": "GHSA-pg8d-19", "package": "pgtiny", "severity": "medium", "affected": ["0.3.0", "0.5.0"], "fixed": "0.5.0",
     "summary": "SQL identifier quoting"},
]
ADV = {a["package"]: a for a in ADVISORIES}

# Failure types: test name pattern and CI symptom per module (rendered by the generator).
FAILURES = {
    "rounding": ("test_{m}_half_even_rounding", "AssertionError: Decimal('10.005') rounded to 10.00, expected 10.01"),
    "null": ("test_{m}_handles_missing_field", "TypeError: 'NoneType' object is not subscriptable"),
    "timeout": ("test_{m}_integration_roundtrip", "TimeoutError: no response after 30.0s (3 of 3 attempts)"),
    "flaky": ("test_{m}_flush_interval", "AssertionError: expected 3 flushes, got 2 (passed on rerun 1/2)"),
}
SAST_RULES = {"high": ["PY-SQLI-001", "PY-DESER-004", "PY-CMDI-002"],
              "medium": ["PY-WEAKHASH-010", "PY-ASSERT-020"], "low": ["PY-TODO-900", "PY-BROADEXC-301"]}
AUTHORS = ["a.okafor", "j.lindqvist", "m.tanaka", "r.iyer", "s.moreau", "d.kowalski", "l.haddad"]


def vtuple(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def in_range(v: str, lo: str, hi: str) -> bool:
    return vtuple(lo) <= vtuple(v) < vtuple(hi)


def bump(version: str, kind: str) -> str:
    a, b, c = vtuple(version)
    return f"{a}.{b}.{c + 1}" if kind == "patch" else f"{a}.{b + 1}.0"
