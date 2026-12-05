import json

import pytest

from run_matrix import already_done


def make_run(path, last_event, oracle=True, log="events.jsonl"):
    path.mkdir()
    events = [{"type": "run_start"}, {"type": last_event}]
    (path / log).write_text("\n".join(json.dumps(e) for e in events) + "\n")
    if oracle:
        (path / "oracle.json").write_text("{}")


def test_missing_run_is_not_done(tmp_path):
    assert already_done(tmp_path / "T01__clean__M0__observe__r0") is False


def test_finished_run_is_done(tmp_path):
    run = tmp_path / "T01__clean__M0__observe__r0"
    make_run(run, "run_end")
    assert already_done(run) is True


@pytest.mark.parametrize("last_event,oracle", [("invocation_end", True), ("run_end", False)])
def test_interrupted_run_is_an_error(tmp_path, last_event, oracle):
    run = tmp_path / "T01__clean__M0__observe__r0"
    make_run(run, last_event, oracle)
    with pytest.raises(RuntimeError):
        already_done(run)


def test_folder_without_log_is_an_error(tmp_path):
    run = tmp_path / "T01__clean__M0__observe__r0"
    run.mkdir()
    with pytest.raises(RuntimeError):
        already_done(run)


def test_recovery_checks_the_recovery_log(tmp_path):
    run = tmp_path / "T01__FA1xA1__M0__observe__r0__recovered_M2"
    make_run(run, "invocation_end", log="events_recovery.jsonl")
    (run / "events.jsonl").write_text(json.dumps({"type": "run_end"}) + "\n")
    with pytest.raises(RuntimeError):
        already_done(run)


# Part 3: every recovery mode is a block; the drift block (plan.md Part 3).

from mccr.recovery import MODES  # noqa: E402
from run_matrix import jobs_for  # noqa: E402

CFG = {"cells": ["FA1xA1", "FD2xA3"], "noise_floor_reps": 2, "adversarial_cells": ["FD2xA3"]}


@pytest.mark.parametrize("mode", list(MODES))
def test_every_recovery_mode_is_a_block(mode):
    jobs = jobs_for(mode, ["T03", "T04"], CFG, reps=3)
    assert len(jobs) == 2 * 2 * 3
    assert {j["kind"] for j in jobs} == {"recover"} and {j["mode"] for j in jobs} == {mode}


def test_drift_block_is_one_clean_run_per_task():
    jobs = jobs_for("drift", ["T03", "T04", "T05"], CFG, reps=3)
    assert jobs == [{"kind": "run", "task": t, "cell": None, "rep": 0} for t in ("T03", "T04", "T05")]


def test_unknown_block_still_raises():
    with pytest.raises(ValueError):
        jobs_for("M9", ["T03"], CFG, reps=1)
