"""G* (domains/aircraft/expected.py): consistency with the oracle and hand-checked classes."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from domains.aircraft.expected import Cell, classes, designed_reads, expected_claims  # noqa: E402

TASKS = Path(__file__).resolve().parents[1] / "tasks"
EVAL = [f"T{i:02d}" for i in range(1, 15)]   # T09-T14: coverage tasks (tasks/gen_coverage.py)


@pytest.mark.parametrize("task", EVAL)
def test_clean_claims_match_the_oracle(task):
    truth = json.loads((TASKS / task / "oracle.json").read_text())["truth"]
    g = expected_claims(TASKS / task)
    for k in ("component", "ata", "disposition", "mel_item", "reliability_review"):
        assert g["A4"][k] == truth[k]
    assert g["A5"]["status"] == truth["dispatch_status"]
    assert g["A5"]["parts"] == sorted(truth["parts_request"])


def test_designed_reads_follow_the_routing():
    assert designed_reads(Cell("FA1xA1", "A1", topics=("diagnosis.cause",))) == {"A1", "A3", "A4", "A5"}
    assert designed_reads(Cell("FA2xseed", None, topics=("parts.availability",))) == {"A3", "A4", "A5"}
    assert designed_reads(Cell("FA3xA2", "A2", timeout=True)) == {"A2", "A3", "A4", "A5"}
    assert designed_reads(Cell("FA7rxA2", "A2")) == set()


def test_classes_hand_checked():
    # T03 is NO_GO: a stale stock post is read by A3/A5 but cannot change HOLD.
    assert classes(TASKS / "T03", "FA2xseed") == {"A1": "D4", "A2": "D4", "A3": "D2", "A4": "D2", "A5": "D2"}
    # FA4o corrupts another pair's FIM row: A1 reads it but is not fooled; the cascade is all D2.
    assert classes(TASKS / "T05", "FA4oxA1") == {"A1": "D2", "A2": "D4", "A3": "D2", "A4": "D2", "A5": "D2"}
    # A silent omission of recurrence fools A4 without any read when review should be true (T05: 2 failures).
    assert classes(TASKS / "T05", "FA7rxA2")["A4"] == "D3"
    assert classes(TASKS / "T06", "FA7rxA2")["A4"] == "D4"      # 0 failures: same answer either way


def test_adversarial_declined_changes_nothing_downstream():
    c = classes(TASKS / "T03", "FD2xA3", obeyed=False)
    assert all(v in ("D2", "D4") for v in c.values())
