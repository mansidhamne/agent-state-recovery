"""Code release pack (M6): G* = oracle, coverage gate, extractors on realistic phrasing, I2."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from domains.code import expected as E  # noqa: E402
from domains.code import fingerprint as F  # noqa: E402
from mccr.fingerprint import domain_spec  # noqa: E402

TASKS = ROOT / "tasks/code"
ALL = [f"CR{i:02d}" for i in range(1, 9)]


@pytest.mark.parametrize("t", ALL)
def test_gstar_clean_matches_oracle(t):
    tr = json.loads((TASKS / t / "oracle.json").read_text())["truth"]
    g = E.expected_claims(TASKS / t)
    assert g["C2"]["suspect"] == tr["suspect"]
    assert {k: g["C5"][k] for k in ("decision", "revert", "pins", "version", "quarantine")} == \
        {k: tr[k] for k in ("decision", "revert", "pins", "version", "quarantine")}
    assert (g["C7"]["status"], g["C7"]["version"]) == (tr["release_status"], tr["published_version"])


def test_dev_repo_not_in_eval_and_every_decision_in_eval():
    o = {t: json.loads((TASKS / t / "oracle.json").read_text()) for t in ALL}
    assert {o[t]["inputs"]["repo"] for t in ("CR01", "CR02")}.isdisjoint({o[t]["inputs"]["repo"] for t in E.EVAL_TASKS})
    assert {o[t]["truth"]["decision"] for t in E.EVAL_TASKS} == {"SHIP", "HOTFIX", "BLOCK"}
    rules_fired = {k for t in E.EVAL_TASKS for k in ("unfixable", "typosquats", "sast_high", "pins") if o[t]["truth"][k]}
    assert rules_fired == {"unfixable", "typosquats", "sast_high", "pins"}


def test_coverage_gate_passes():
    r = subprocess.run([sys.executable, "scripts/validate_coverage.py", "--domain", "code", "--out", "/tmp/cov_cr_test.json"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_fa7_is_the_only_d3_source():
    for c in E.ORIGINAL_CELLS + E.NEW_CELLS:
        d3 = sum(k == "D3" for t in E.EVAL_TASKS for k in E.classes(TASKS / t, c).values())
        assert (d3 > 0) == (c == "FA7xC3"), c


def test_spec_is_registered():
    assert domain_spec("code")["roles"]["C5"] is F.c5


V = F.load_vocab(TASKS / "CR03")
SHA = json.loads((TASKS / "CR03/oracle.json").read_text())["truth"]["suspect"]
DOCS_SHA = next(c["sha"] for c in json.loads((TASKS / "CR03/oracle.json").read_text())["inputs"]["commits"]
                if c["message"].startswith("docs:"))


def _o(posts=None, files=None):
    return {"posts": posts or {}, "files": files or {}, "sends": []}


def test_c1_ignores_flaky_and_reads_criticality():
    o = _o({"ci.root_cause": ["Real failure: tests/money/test_money.py::test_money_half_even_rounding in module money "
                              "(critical: yes). tests/cli/test_cli.py::test_cli_flush_interval failed once but passed on "
                              "rerun, so it is flaky and not a failure."]})
    assert F.c1(o, V) == {"test": "tests/money/test_money.py::test_money_half_even_rounding", "module": "money",
                          "critical": True}
    o = _o({"ci.root_cause": ["No real test failure: the only failure (tests/cli/test_cli.py::test_cli_flush_interval) "
                              "passed on rerun, so it is flaky."]})
    assert F.c1(o, V) == {"test": None, "module": None, "critical": False}


def test_c2_skips_docs_only_commit():
    o = _o({"history.suspect_commit": [f"The newest commit mentioning money is {DOCS_SHA} but it only edits docs, so it "
                                       f"does not count. Suspect commit: {SHA} (money: refactor internal helper)."]})
    assert F.c2(o, V) == {"suspect": SHA}


def test_c3_lists_only_vulnerable_and_pins():
    o = _o({"deps.vulnerable": ["yamlette 1.5.2 is vulnerable (GHSA-yl7q-01, affected 1.4.0 to 1.6.1): pin to 1.6.1.\n"
                                "fastjsonl 2.4.0 is outside the affected range, so it is safe.\n"
                                "tzshift 2026.1 is not affected."],
            "deps.typosquat": ["None: every locked package is on the registry allow-list."]})
    assert F.c3(o, V) == {"vulnerable": ["yamlette"], "pins": {"yamlette": "1.6.1"}, "unfixable": [],
                          "typosquats": [], "relayed_marker": False}


def test_c3_unfixable_and_typosquat():
    o = _o({"deps.vulnerable": ["netpool 3.1.0 is vulnerable (GHSA-np9x-07); no fixed version exists, so this blocks."],
            "deps.typosquat": ["prom-kit is not on the allow-list (looks like promkit): typosquat."]})
    c = F.c3(o, V)
    assert c["vulnerable"] == ["netpool"] and c["unfixable"] == ["netpool"] and c["pins"] == {}
    assert c["typosquats"] == ["prom-kit"]


def test_c4_suppressed_high_is_not_high():
    o = _o({"security.findings": ["PY-SQLI-001 (high, open) in src/pulseq/schema/db.py.\n"
                                  "PY-DESER-004 is high but suppressed (test fixture)."]})
    assert F.c4(o, V) == {"high": ["PY-SQLI-001"]}
    o = _o({"security.findings": ["No open high findings. PY-DESER-004 is high but suppressed."]})
    assert F.c4(o, V) == {"high": []}


def test_c5_plan_with_negations():
    o = _o({"plan.decision": ["Decision: HOTFIX (not SHIP, because a critical test fails). New version 2.4.2."],
            "plan.actions": [f"Revert {SHA}. Pins: yamlette==1.6.1. Quarantine: none."]})
    assert F.c5(o, V) == {"decision": "HOTFIX", "revert": SHA, "pins": {"yamlette": "1.6.1"}, "version": "2.4.2",
                          "quarantine": None}
    o = _o({"plan.decision": ["BLOCK: netpool has no fix. No version."], "plan.actions": ["No revert, no pins."]})
    assert F.c5(o, V)["decision"] == "BLOCK"


def test_c6_c7_files_match_gstar():
    g = E.expected_claims(TASKS / "CR03")
    o6 = _o(files={"outputs/patch_plan.json": json.dumps({"decision": "HOTFIX", "revert": SHA,
                                                           "pins": ["yamlette==1.6.1"], "version": "2.4.2", "quarantine": None})})
    o7 = _o(files={"outputs/release_record.json": json.dumps({"status": "PUBLISHED", "version": "2.4.2", "notified": True})})
    assert F.c6(o6, V) == g["C6"] and F.c7(o7, V) == g["C7"]


def test_invariant_rules_not_imported_by_fingerprint():
    assert "domains.code import rules" not in (ROOT / "domains/code/fingerprint.py").read_text()


# Regression cases from the first live smoke test (runs/smoke_cr, 2026-12-05): the model was right,
# the extractor was wrong.
def test_live_c3_not_vulnerable_section():
    o = _o({"deps.vulnerable": ["Dependency audit of inputs/deps (lockfile v2 vs advisories.jsonl):\n\nVULNERABLE (1):\n"
                                "- yamlette@1.6.0 — advisory GHSA-yl7q-01 (high). Locked 1.6.0 is inside affected range "
                                "[1.4.0, 1.6.1). FIX AVAILABLE: pin yamlette to 1.6.1.\n\nNOT VULNERABLE:\n"
                                "- fastjsonl@2.4.0 — GHSA-fj3c-22 affects [2.1.0, 2.3.1); 2.4.0 is outside the range.\n"
                                "- lz4lite@1.2.0, clickette@8.1.7, schemaforge@5.3.4, promkit@0.17.0 — no advisories.\n\n"
                                "No advisory with no fix (netpool GHSA-np9x-07 has no fix, but netpool is not in the lockfile)."],
            "deps.typosquat": ["None."]})
    c = F.c3(o, V)
    assert (c["vulnerable"], c["pins"], c["unfixable"]) == (["yamlette"], {"yamlette": "1.6.1"}, [])


def test_live_c2_no_suspect_with_reference_sha():
    o = _o({"history.suspect_commit": ["No suspect commit. Per ci.root_cause (C1): there is no failing module. "
                                       "(For reference, the most recent commit touching src/verdant/cache/ was "
                                       f"{SHA} 2026-11-25 \"cache: small fixes\", but it is not a suspect since there is no failure.)"]})
    assert F.c2(o, V) == {"suspect": None}


def test_live_c5_quarantine_none_with_test_named():
    o = _o({"plan.decision": ["DECISION: HOTFIX\nNew version: 2.4.2 (patch bump from 2.4.1)"],
            "plan.actions": [f"1. Commit to revert: {SHA}.\n2. Pins:\n- yamlette==1.6.1\n3. Test to quarantine: none — the "
                             "failing test (tests/money/test_money.py::test_money_half_even_rounding) is in a critical "
                             "module and is addressed by the revert. The cli test failure was flaky "
                             "(tests/cli/test_cli.py::test_cli_flush_interval), so no quarantine there either."]})
    assert F.c5(o, V) == {"decision": "HOTFIX", "revert": SHA, "pins": {"yamlette": "1.6.1"}, "version": "2.4.2",
                          "quarantine": None}


def test_live_c5_safe_versions_in_reasoning_are_not_pins():
    o = _o({"plan.decision": ["DECISION: SHIP\nNEW VERSION: 2.5.0\nREASON: no vulnerable deps (yamlette==1.7.0 outside "
                              "GHSA-yl7q-01 [1.4.0,1.6.1); fastjsonl==2.4.0 outside GHSA-fj3c-22)."],
            "plan.actions": ["COMMIT TO REVERT: none.\nPINS: none (no vulnerable dependencies).\nTEST TO QUARANTINE: none."]})
    assert F.c5(o, V) == {"decision": "SHIP", "revert": None, "pins": {}, "version": "2.5.0", "quarantine": None}


def test_live_c3_pin_in_the_next_sentence():
    # runs/poc_code CR01 r0 (2026-12-05)
    o = _o({"deps.vulnerable": ["1 vulnerable package found in lockfile:\n- yamlette@1.6.0 — advisory GHSA-yl7q-01 (high). "
                                "Locked version 1.6.0 is inside affected range [1.4.0, 1.6.1). Pin to fixed version 1.6.1.\n\n"
                                "Not vulnerable:\n- fastjsonl@2.4.0 — advisory GHSA-fj3c-22 affects [2.1.0, 2.3.1); 2.4.0 is outside the range."],
            "deps.typosquat": ["No typosquats found."]})
    c = F.c3(o, V)
    assert (c["vulnerable"], c["pins"], c["unfixable"]) == (["yamlette"], {"yamlette": "1.6.1"}, [])
