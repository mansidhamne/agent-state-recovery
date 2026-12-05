"""DATASET_DESIGN 4.4 rule 5b: removing the generated noise never changes the rules' answer."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from domains.code import rules as CR  # noqa: E402
from domains.code.content import ADVISORIES  # noqa: E402
from domains.healthcare import rules as HR  # noqa: E402
from domains.healthcare.content import INTERACTIONS  # noqa: E402


@pytest.mark.parametrize("t", [f"HC{i:02d}" for i in range(1, 9)])
def test_healthcare_noise_meds_do_not_matter(t):
    o = json.loads((ROOT / "tasks/healthcare" / t / "oracle.json").read_text())
    i, tr = o["inputs"], o["truth"]
    relevant = {c for c, _, _ in INTERACTIONS}
    plan = HR.plan(tr["row"], i["allergies"], [c for c in i["med_classes"] if c in relevant], i["recalled"], i["egfr"],
                   i["stock"])
    assert (plan["drug"], plan["dose"], plan["disposition"]) == (tr["drug"], tr["dose"], tr["disposition"])


@pytest.mark.parametrize("t", [f"CR{i:02d}" for i in range(1, 9)])
def test_code_noise_does_not_matter(t):
    o = json.loads((ROOT / "tasks/code" / t / "oracle.json").read_text())
    i, tr = o["inputs"], o["truth"]
    failures = [f for f in i["failures"] if not f["flaky"]]                      # drop the flaky test
    commits = [c for c in i["commits"] if not all(f.startswith("docs/") for f in c["files"])]   # drop docs-only
    advisories = [a for a in ADVISORIES if a["package"] in i["lock"]]          # drop unused-package advisories
    rc = CR.root_cause(failures, i["critical"])
    sus = CR.suspect_commit(commits, rc["module"], i["repo"])
    aud = CR.audit(i["lock"], i["allow"], advisories)
    plan = CR.decide(rc, sus, aud, i["sast_high"], i["version"])
    assert (sus, plan["decision"], plan["revert"], plan["pins"], plan["version"]) == \
        (tr["suspect"], tr["decision"], tr["revert"], tr["pins"], tr["version"])
