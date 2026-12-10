"""Coverage dataset (tasks/gen_coverage.py): T09-T14 are solvable, variants are well formed, and the
coverage gate passes on T03-T14 with every cell (DATASET_DESIGN.md section 3)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from mccr.llm import ScriptedClient
from mccr.orchestrator import run_task
from mccr.scripted_crew import SCRIPT

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks"
COVERAGE = [f"T{i:02d}" for i in range(9, 15)]
OPS = {"replace_file", "omit_post", "seed_post", "spoof_post"}


@pytest.mark.parametrize("task", COVERAGE)
def test_scripted_crew_solves_each_coverage_task(task, tmp_path):
    run = run_task(TASKS / task, tmp_path, ScriptedClient(SCRIPT))
    oracle = json.loads((run / "oracle.json").read_text())
    assert oracle["pass"], oracle["checks"]


@pytest.mark.parametrize("task", [f"T{i:02d}" for i in range(1, 15)])
def test_cov_variants_are_well_formed(task):
    cov = TASKS / task / "fault_variants/cov"
    for fid in ("fa4o", "fa7r", "fa7l", "fa2h", "fd1p", "fd2p"):
        spec = json.loads((cov / f"{fid}.json").read_text())
        assert spec["op"] in OPS
        if spec["op"] == "replace_file":
            assert (TASKS / task / spec["variant_file"]).exists()
            assert (TASKS / task / "world" / spec["path"]).exists()


def test_offrow_fim_differs_only_in_another_pair():
    fa1 = json.loads((TASKS / "T05/fault_variants/fa1.json").read_text())
    clean = (TASKS / "T05/world/inputs/fim/fim.md").read_text().splitlines()
    bad = (TASKS / "T05/fault_variants/cov/fa4o_fim.md").read_text().splitlines()
    changed = [b for a, b in zip(clean, bad) if a != b]
    assert len(changed) == 1
    assert fa1["component"] not in changed[0] and fa1["distractor"] not in changed[0]


def test_coverage_gate_passes_on_the_full_dataset(tmp_path):
    tasks = ",".join(f"T{i:02d}" for i in range(3, 15))
    r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_coverage.py"), "--tasks", tasks,
                        "--cells", "all", "--out", str(tmp_path / "cov.json")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
