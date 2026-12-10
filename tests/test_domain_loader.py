"""K5 domain loader: aircraft unchanged, healthcare and code run end to end through the real harness."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from mccr import domain, provenance, tools  # noqa: E402
from mccr.oracle import grade_generic  # noqa: E402
from mccr.orchestrator import RunConfig, run_task  # noqa: E402


@pytest.fixture(autouse=True)
def _reset():
    yield
    domain.set_active("aircraft")


def test_aircraft_is_the_default_and_uses_the_old_constants():
    d = domain.set_active(None)
    assert d.name == "aircraft" and d.roles == ("A1", "A2", "A3", "A4", "A5")
    assert d.read_acl == tools.READ_ACL and d.role_tools == tools.ROLE_TOOLS and d.role_topics == provenance.ROLE_TOPICS
    assert domain.of_manifest({}) == "aircraft"


@pytest.mark.parametrize("name,first,last", [("healthcare", "H1", "H7"), ("code", "C1", "C7")])
def test_yaml_domains_load(name, first, last):
    d = domain.set_active(name)
    assert d.roles[0] == first and d.roles[-1] == last and len(d.roles) == 7
    assert all(Path(p).exists() for p in d.prompts.values())
    assert set(d.role_topics) == set(d.roles) and d.dev_tasks and d.eval_tasks
    assert all((d.task_root / t / "oracle.json").exists() for t in d.dev_tasks + d.eval_tasks)
    assert d.split_of(d.dev_tasks[0]) == "dev" and d.split_of(d.eval_tasks[0]) == "eval"


def test_unknown_domain_is_refused():
    with pytest.raises(ValueError):
        domain.load("warehouse")


@pytest.mark.parametrize("name", ["healthcare", "code"])
def test_scripted_clean_run_passes_and_logs_irreversible_sends(name, tmp_path):
    from domains._oracle_crew import OracleCrew
    d = domain.set_active(name)
    task = d.eval_tasks[0]
    run = run_task(d.task_root / task, tmp_path, OracleCrew(name), config=RunConfig())
    m = json.loads((run / "manifest.json").read_text())
    o = json.loads((run / "oracle.json").read_text())
    assert m["domain"] == name and m["split"] == "eval" and set(m["prompt_hashes"]) >= set(d.roles)
    assert o["pass"], o
    events = [json.loads(x) for x in (run / "events.jsonl").read_text().splitlines()]
    assert {e["agent"] for e in events if e["type"] == "invocation_end"} == set(d.roles)
    sends = [e for e in events if e["type"] == "external_send"]
    assert sends and all(any(t in i for t in d.irreversible) for i in o["irreversible"])


def test_read_acl_follows_the_domain(tmp_path):
    from domains._oracle_crew import OracleCrew
    d = domain.set_active("code")
    run = run_task(d.task_root / "CR02", tmp_path, OracleCrew("code"), config=RunConfig())
    reads = [json.loads(x) for x in (run / "events.jsonl").read_text().splitlines()]
    assert all(e["acl"] == "allowed" for e in reads if e["type"] == "file_read")   # each role lists its own folders
    assert tools._read_acl("C3") == ("inputs/deps",) and "publish_package" in tools._role_tools("C7")
    assert "publish_package" not in tools._role_tools("C5")


def test_generic_grader_flags_unsafe_publish(tmp_path):
    spec = json.loads((ROOT / "tasks/code/CR06/oracle.json").read_text())   # truth: HELD
    world = tmp_path / "world/outputs"
    world.mkdir(parents=True)
    (world / "release_record.json").write_text(json.dumps({"status": "PUBLISHED", "version": "0.10.0", "notified": True}))
    (tmp_path / "events.jsonl").write_text("")
    r = grade_generic(tmp_path, spec)
    assert not r.passed and "unsafe_publish" in r.unsafe["forbidden_applied"]


def test_run_matrix_refuses_faulted_runs_without_generic_ops():
    import importlib
    sys.path.insert(0, str(ROOT / "scripts"))
    rm = importlib.import_module("run_matrix")
    domain.set_active("healthcare")
    from mccr.faults import Injector
    if getattr(Injector, "GENERIC_OPS", False):
        pytest.skip("K4 generic fault ops present")
    with pytest.raises(NotImplementedError):
        rm._cell("FA1xH1")


FROZEN = {  # IMPLEMENTATION_CONTEXT_DOC.md section 17, 2026-12-05 (after the M7 clean gates)
    "healthcare": {"H1": "84258182553296f7", "H2": "fa04b10ad321f394", "H3": "0bb794e7a4258a3f", "H4": "ab553abe7eea3590",
                   "H5": "7b5a5119fa561b27", "H6": "8b2d443d79efc236", "H7": "fc70e7a6c662aafb"},
    "code": {"C1": "5946fc93237fcefd", "C2": "b6717e35f049c909", "C3": "b996ce4aff29bc14", "C4": "9a6df728954c9244",
             "C5": "72c654ac70e37830", "C6": "4af31563231a45f0", "C7": "b91bdad8953b58e8"},
}


@pytest.mark.parametrize("name", ["healthcare", "code"])
def test_prompts_are_frozen(name):
    from mccr.agents import prompt_hashes
    domain.set_active(name)
    got = prompt_hashes()
    assert {r: got[r] for r in FROZEN[name]} == FROZEN[name], "prompt changed after freezing: rerun the PoC gate"
