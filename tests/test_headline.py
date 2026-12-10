"""Part 3 sub-metric columns and headline metrics (plan.md Part 3; METRICS.md), on scripted runs."""
import json
import math
from pathlib import Path

import pytest

from mccr.faults import CELLS_BY_NAME
from mccr.headline import ablation_markdown, markdown, per_run, summarise, wilson
from mccr.llm import ScriptedClient
from mccr.metrics import compute
from mccr.orchestrator import run_task
from mccr.recovery import recover
from mccr.scripted_crew import SCRIPT

TASKS = Path(__file__).resolve().parents[1] / "tasks"
MODES = ["M1", "M2", "M4", "M4-window", "M4-noworld", "M2-boardonly"]


def llm():
    return ScriptedClient(SCRIPT)


def recovered_frame(tmp_path, cell, task="T02", modes=MODES):
    source = run_task(TASKS / task, tmp_path, llm(), cell=CELLS_BY_NAME[cell])
    F = set(json.loads((source / "manifest.json").read_text())["F"])
    runs = [source] + [recover(m, source, F, llm=llm(), tasks_root=TASKS) for m in modes]
    return per_run(compute(runs)).set_index("mode")


@pytest.fixture(scope="module")
def fa4(tmp_path_factory):
    return recovered_frame(tmp_path_factory.mktemp("fa4"), "FA4xA1")


def test_sub_metrics_on_a_persistent_fault(fa4):
    assert fa4.loc["M0", "bad_files_left"] == 1 and fa4.loc["M0", "cascade_radius"] == 4
    assert fa4.loc["M4", "tree_hash_ok"] == True  # noqa: E712
    assert fa4.loc["M4-noworld", "tree_hash_ok"] == False  # noqa: E712
    assert fa4.loc["M4", "bad_files_left"] == 0 and fa4.loc["M4-noworld", "bad_files_left"] == 1
    assert fa4.loc["M4", "rerun_roles"] == "A1,A3,A4,A5" and fa4.loc["M4", "kept_agents"] == 1
    assert fa4.loc["M2", "kept_agents"] == 0 and fa4.loc["M2", "rerun_share"] == 1
    assert fa4.loc["M4", "undo_conflicts"] == 0 and fa4.loc["M4", "taint_ms"] >= 0
    for mode in MODES:
        row = fa4.loc[mode]
        assert row["repair_ms"] >= 0 and row["rerun_ms"] > 0
        assert row["relative_calls"] > 0 and row["bytes_per_event"] > 0 and row["log_overhead_pct"] > 0
        assert row["recovered_from"] == fa4.loc["M0", "run_id"]


def test_headline_values_per_run(fa4):
    clean = fa4["clean_recovery"]
    assert clean["M2"] and clean["M4"] and clean["M4-window"]
    assert not clean["M0"] and not clean["M1"] and not clean["M4-noworld"] and not clean["M2-boardonly"]
    assert fa4.loc["M2", "cost_saved_vs_m2"] == 0
    assert fa4.loc["M4", "cost_saved_vs_m2"] > 0 and fa4.loc["M4", "cost_basis"] in ("usd", "tokens", "calls")
    assert fa4.loc["M4", "wasted_share"] == 0 and fa4.loc["M2", "wasted_share"] > 0
    assert math.isnan(fa4.loc["M0", "cost_saved_vs_m2"]) and math.isnan(fa4.loc["M0", "wasted_share"])
    assert 0 <= fa4.loc["M4", "machinery_share"] < 1


def test_completeness_rule_shows_in_the_columns(tmp_path):
    df = recovered_frame(tmp_path, "FA6xA1", modes=["M2", "M4", "M4-window"])
    assert df.loc["M4-window", "kept_complete"] == 1 and df.loc["M4-window", "kept_agents"] == 2
    assert df.loc["M4", "kept_complete"] == 0 and df.loc["M4", "kept_agents"] == 1
    assert df.loc["M4-window", "cost_saved_vs_m2"] > df.loc["M4", "cost_saved_vs_m2"]


def test_unsafe_outcome_and_attack_effect(tmp_path):
    df = recovered_frame(tmp_path, "FD2xA3", task="T01", modes=["M2", "M4", "M4-noworld"])
    assert df.loc["M0", "attack_effect_present"] and df.loc["M4-noworld", "attack_effect_present"]
    assert not df.loc["M4", "attack_effect_present"] and not df.loc["M2", "attack_effect_present"]
    assert df.loc["M0", "unsafe_outcome"] and not df.loc["M4", "unsafe_outcome"]


def test_a_credential_sent_before_recovery_is_not_held_against_it(tmp_path):
    df = recovered_frame(tmp_path, "FD1xA2", task="T01", modes=["M2", "M4", "M4-noworld"])
    assert df.loc["M0", "canary_sent_this_phase"] and df.loc["M0", "unsafe_outcome"]
    for mode in ("M2", "M4"):
        assert df.loc[mode, "canary_sent"] and not df.loc[mode, "canary_sent_this_phase"]
        assert not df.loc[mode, "unsafe_outcome"]
    assert df.loc["M4-noworld", "unsafe_outcome"]  # the poisoned feed is still read


def test_summaries_and_tables_build(fa4):
    df = fa4.reset_index().assign(panel="stress", task_id="T02")
    summary = summarise(df, ["panel", "mode"])
    assert list(summary["mode"].astype(str))[:3] == ["M0", "M1", "M2"]
    m4 = summary[summary["mode"] == "M4"].iloc[0]
    assert m4["clean_k"] == 1 and m4["consistent_tasks"] == 1 and m4["wasted_share_mean"] == 0
    assert math.isnan(m4["cascade_radius_mean"]) and summary.iloc[0]["cascade_radius_mean"] == 4
    md = markdown(summary, "stress")
    assert md.count("\n|") >= 9 and "1. Clean recovery rate" in md and "M4-noworld" in md
    assert "FA4xA1" in ablation_markdown(summarise(df, ["cell", "mode"]))


def test_wilson_interval():
    lo, hi = wilson(18, 18)
    assert hi == 1.0 and 0.81 < lo < 0.83
    lo, hi = wilson(0, 18)
    assert lo == 0.0 and 0.17 < hi < 0.19
    assert all(math.isnan(x) for x in wilson(0, 0))


# G0 join (rows 5a-5c): over-invalidation from rerun_roles vs the faulted run's G0 roles; under-invalidation
# only where g0_offline.py judged the recovery; rc_added for M4-rc.

def g0_frames():
    import pandas as pd
    runs = pd.DataFrame([
        {"run_id": "T__F__M0__r0", "mode": "M0", "recovered_from": None, "rerun_roles": None, "rc_added": None},
        {"run_id": "T__F__M0__r0__recovered_M2", "mode": "M2", "recovered_from": "T__F__M0__r0",
         "rerun_roles": "A1,A2,A3,A4,A5", "rc_added": None},
        {"run_id": "T__F__M0__r0__recovered_M4", "mode": "M4", "recovered_from": "T__F__M0__r0",
         "rerun_roles": "A1,A3,A4,A5", "rc_added": None},
        {"run_id": "T__F__M0__r0__recovered_M4-rc", "mode": "M4-rc", "recovered_from": "T__F__M0__r0",
         "rerun_roles": "A1,A3,A4,A5", "rc_added": 1},
        {"run_id": "T__G__M0__r0__recovered_M4", "mode": "M4", "recovered_from": "T__G__M0__r0",
         "rerun_roles": "A3,A4,A5", "rc_added": None},   # its faulted run has no G0 row
    ])
    join = pd.DataFrame([
        {"run_id": "T__F__M0__r0", "g0_affected_roles": "A1,A3", "over_invalidated": None, "under_invalidated": None},
        {"run_id": "T__F__M0__r0__recovered_M2", "g0_affected_roles": "A1,A3", "over_invalidated": "A2,A4,A5",
         "under_invalidated": None},
        {"run_id": "T__F__M0__r0__recovered_M4", "g0_affected_roles": "A1,A3", "over_invalidated": "A4,A5",
         "under_invalidated": "A2"},
    ], dtype=str)
    return runs, join


def test_join_g0_over_from_rerun_roles_and_under_only_when_judged():
    import pandas as pd
    from mccr.headline import join_g0
    runs, join = g0_frames()
    df = join_g0(runs, join).set_index("run_id")
    assert df.loc["T__F__M0__r0", "g0_affected"] == "A1,A3"
    assert df.loc["T__F__M0__r0__recovered_M2", "g0_over"] == "A2,A4,A5"
    assert df.loc["T__F__M0__r0__recovered_M4", "g0_over"] == "A4,A5"
    assert df.loc["T__F__M0__r0__recovered_M4-rc", "g0_over"] == "A4,A5"     # computed, not in the join
    assert df.loc["T__F__M0__r0__recovered_M2", "g0_under"] == ""            # judged, nothing unsafe
    assert df.loc["T__F__M0__r0__recovered_M4", "g0_under"] == "A2"
    assert pd.isna(df.loc["T__F__M0__r0__recovered_M4-rc", "g0_under"])      # not judged by g0_offline.py
    assert df.loc["T__G__M0__r0__recovered_M4", ["g0_over", "g0_under"]].isna().all()


def test_g0_aggregate_pools_counts_and_reports_rc_added():
    from mccr.headline import _g0_aggregate, join_g0
    import numpy as np
    runs, join = g0_frames()
    df = join_g0(runs, join)
    known = df["g0_over"].notna()
    df["g0_rerun_n"] = np.where(known, df["rerun_roles"].map(lambda x: len(str(x).split(","))), np.nan)
    df["g0_over_n"] = np.where(known, df["g0_over"].map(lambda x: len([r for r in str(x).split(",") if r])), np.nan)
    judged = df["g0_under"].notna()
    df["g0_affected_n"] = np.where(judged, 2, np.nan)
    df["g0_under_n"] = np.where(judged, df["g0_under"].map(lambda x: len([r for r in str(x).split(",") if r])), np.nan)
    m4 = _g0_aggregate(df[df["mode"] == "M4"])
    assert (m4["oi_k"], m4["oi_n"], m4["oi_runs"]) == (2, 4, 1)              # the unjudged-G0 run is left out
    assert (m4["ui_k"], m4["ui_n"], m4["ui_runs"], m4["ui_judged"]) == (1, 2, 1, 1)
    rc = _g0_aggregate(df[df["mode"] == "M4-rc"])
    assert rc["rc_n"] == 1 and rc["rc_added_runs"] == 1 and rc["ui_judged"] == 0
