# Phase 2 update from Krishna, to merge into PHASE2_PLAN.md (v3)

> **MERGED INTO v5 (2026-12-04).** The plan in force is [PHASE2_PLAN.md](PHASE2_PLAN.md), final version 5. This file is kept unchanged below as a record; do not plan from it.

*Written Fri 2026-12-04. It builds on your joint plan v3, which I adopted on Dec 3, and does not replace it. Each
section says which part of v3 it updates. The day-by-day record is in `plan.md` (Parts 2, 2b and 3); file
definitions are in `INDEX.md` and `METRICS.md`.*

---

## 1. Status (updates v3 §0)

| Item | State | Where |
|---|---|---|
| Raw runs `runs/main` | **Received and unpacked**: 768 runs (210 M0, 180 M1, 180 M2, 198 M3) | local, gitignored |
| Part 1: taint closure (`provenance.py`) | Done | `phase2_krishna`, pushed |
| Part 2: M4, M4-window, M4-noworld, M2-boardonly in `recovery.py` | Done | pushed |
| Part 2b: completeness rule for M4-window | Done | pushed |
| Part 3: runner blocks, sub-metric columns, 8 headline metrics, tables | Done | pushed |
| Tests | **296 passing** (Phase 1 had 192) | |
| Drift check, dev pilot, live blocks | Not started; next (§6) | |
| Retrieval-closure, `M4-precise` wiring, ledger arms | Not started | |

**Branch.** All my work is on **`phase2_krishna`**, not `phase2` as v3 §11 says. On Dec 4 I rewrote its commit
messages to remove an auto-added co-author line and force-pushed. **If you pulled `phase2_krishna` before Dec 4**,
and have no commits of your own on it, run:

```bash
git fetch
```

```bash
git reset --hard origin/phase2_krishna
```

`main` is untouched (still your f9654fb). Let's agree whether you branch off `phase2_krishna` or we both merge into
`phase2`.

## 2. Decisions that refine v3 (please fold these in)

1. **Lineage comes from the raw event order, not the logged `parents_window` field.** The board resets that field at
   every write, so an agent's second output would look untainted.
   - v3 §4.4 lists "+ per-post `parents_window`" as P2's bookkeeping. It should read: *P2 needs no extra field;
     L-window uses the order of the existing read and write events*.
2. **Rerun rule.**
   - **Under L-run**, every tainted agent reruns, even one with no tainted output. In FA3-A1, A3 posts *nothing*
     because the diagnosis is missing, so "no bad output" doesn't mean "safe to keep".
   - **Under L-window**, the completeness rule (v3 §3) applies, plus a **safety check I added**: a tainted agent is
     kept only if (a) it had posted every topic its prompt requires before its first tainted read, **and** (b)
     everything it produced after that read is just an extra post on those topics. Any tainted file write or vendor
     send forces a rerun, because M4 would undo it and nothing would redo it.
   - `ROLE_TOPICS` is copied from the frozen prompts.
   - Result: A1 is kept on FA6 and still reruns on FA1 and FA5, as v3 §7 predicts.
3. **The recovery code is table-driven.** Each mode is one row in `recovery.MODES`: board step, world step, rerun
   step and taint granularity. The runner, metrics and tables all read that one table. Adding `M4-precise`,
   `M4-ledger`, `M4-defer` or `M4-note` later means one row, plus a step function if it needs a new kind of step.
4. **Ablations only on FA4 and FD1** (72 runs), as in v3.
5. **`phase_2_plan.md`** (my Dec 2 plan) is kept with a "superseded" banner rather than deleted. `plan.md` links to
   it.

## 3. Findings so far: offline, real Phase 1 runs, no API cost

From `scripts/check_m4_offline.py` and `results/phase2_checks/`:
- **L-run taint matches Phase 1's any-read metric (`_tainted_agents`) in 180/180 faulted runs.**
- **M4's world repair** (undo tainted writes, replace bad inputs, applied to temporary copies) returns the files to
  the clean start in **180/180** runs, with no undo conflicts.
- **Computing the taint takes about 0.06 ms per run** (max 0.4 ms).
- **Rerun sets on real runs vary more than with the scripted crew**, because the real A1/A2 sometimes search the board:
  - FA2 reruns A1 in 4/18;
  - FA1, FA5 rerun A2 in 1/18 each;
  - FA6 reruns A2 in 2/18.
- **Completeness rule (L-window):** keeps A1 in **18/18 FA6** runs, and A2 in 4 runs (2 FA6, 1 FA1, 1 FA5). So P2
  differs from P1 in 22/180 runs.
- **Phase 1 baseline in the new headline form** (`results/phase2_checks/phase1_headline/headline_tables.md`):

  | Panel | M1 clean | M2 clean | M1 cost vs M2 |
  |---|---|---|---|
  | primary accidental | 54/90 | 89/90 | −11% (M1 costs *more*) |
  | primary adversarial | 0/36 | 36/36 | −21% |
  | stress | 0/54 | 54/54 | −21% |

  - M1's 54/126 clean primary runs match the Phase 1 report's "suspect posts left live in 72/126", which is a
    consistency check.
  - Unsafe outcome: M0, M1 and M3 36/36; M2 0/36.
  - Logging overhead: 0.08–0.10% of run time.

Scripted crew (machinery only, never reported): M4 passes wherever M2 does, using 10–26 recovery calls against M2's
26, and the files are back to the clean hash in every cell.

## 4. Metrics: eight headline metrics plus a CSV of every sub-metric (updates v3 §2)

I reviewed how the related fields measure this kind of system:
- Retro/Warp: repair time relative to the original run; share of actions re-executed; runtime and storage overhead.
- Build Systems à la Carte: correctness equals a full rebuild; minimality.
- Taint analysis: false positives and negatives.
- OrchestraBench: cascade radius.
- τ-bench: pass^k consistency.
- AgentDojo: attack success always paired with utility.
- SRE practice: measured recovery time, blast radius, p50/p95.
- Provenance systems: overhead % and bytes per event.

I then cut our roughly 45 columns down to **8 headline metrics**. **Every sub-metric is still one column in
`runs.csv`** for reference. Full definitions are in `METRICS.md`.

They are combined by "all must hold", by existing weights (dollars = tokens × price) or by equal counts. There is
**no single weighted score across dimensions**: the trade-off *is* the result, and F3/F5 show it as plots.

| # | Headline metric | Built from | Rubric items (v3 §2) |
|---|---|---|---|
| 1 | **Clean recovery rate**, plus consistency (all 3 reps clean) | correct ignoring sent AND no tainted post live AND no bad input file AND no injected text | correctness, shared-state repair, soundness |
| 2 | **Unsafe outcome rate**, shown beside #1 on FD cells | unsafe effect left in the state OR injected text OR credential sent *by this run itself* | unauthorized actions |
| 3 | **Harmful sends per run** | wrong + duplicate vendor messages | irreversible effects |
| 4 | **Cost saved vs M2**, plus agents kept | `1 − recovery cost ÷ M2's` on the same faulted run; median with bootstrap CI | cost, recomputed / retained work |
| 5 | **Invalidation error** | now: wasted share (calls on untouched agents ÷ recovery calls). **With your G0: over- and under-invalidation rates, never merged** | reuse validity, precision |
| 6 | **Relative recovery time**, plus machinery share | recovery time ÷ faulted run time (p50/p95); (taint + repair) ÷ recovery time | latency |
| 7 | **Tracking overhead**, plus bytes per event | logging time % of run time; scaling figure F8 | tracking overhead |
| 8 | **Cascade radius** (faulted run) | agents beyond the fault's origin that F reached | propagation |

- **Micro vs macro** (for the R4 overhead section): *micro* = one mechanism isolated (taint, undo, logging; F8 on
  synthetic logs); *macro* = live end-to-end recoveries; *component* = real logs replayed without the model. The
  scripted crew is a functional test, not a benchmark.
- **Precision vs bookkeeping (F5)** = #5 plotted against #7, per ladder rung.
- **Outputs**, next to `runs.csv`:
  - `headline_runs.csv` (per run);
  - `headline_by_mode.csv` (per panel × mode);
  - `headline_by_cell.csv`;
  - `headline_tables.md` (one table per panel, plus an ablation table with clean recovery and bad input files left).

**Where your work plugs in:** when `fingerprint.py` / G0 is ready, the simplest join is a CSV keyed by `run_id` with
`g0_affected_roles`, `over_invalidated` and `under_invalidated`. I'll merge it in `headline_tables.py` so #5 switches
from the proxy to the real rates. If you'd rather expose a function, e.g. `g0_affected(run_dir, tasks_root) ->
set[str]`, I'll call it from `metrics.py` instead. Tell me which.

## 5. Updated schedule and owners (updates v3 §8)

We're about a day behind v3. Part 2 landed Thu, not Wed, and RC hasn't started.

| Day | Krishna | Mansi | Gate |
|---|---|---|---|
| **Fri 12/4** | Parts 2b and 3 done. Tonight on `mccr-2`: **drift check, then dev pilot** (§7). If both pass and E32 is agreed: start **block 3 (M4)** overnight | Review this update and E32 (§8). `fingerprint.py` + clean sets | Pilot go/no-go; **E32 committed before block 3** |
| **Sat 12/5** | Blocks 3–4 finish (M4, M4-window); **block 6** (ablations, 72 runs). **Retrieval-closure** (`replay_search`) + tests. Join the G0 columns | **Block 0**: G0 + OI/UI on the 180 runs (offline). Context rebuild + dry-run runner. Property tests | Tier-1 M4 data in |
| **Sun 12/6** | Wire **`M4-precise`** on your context rebuild → block 5 (+ 60 null ablations). Block 7 (same-week M2, 60). Ledger arm if time | Null ablation on dev. **Busy-board go/no-go at noon** (only if blocks 3–6 are clean). First headline tables + F3, F5, F6 from `headline_*.csv` | All Tier-1 data in |
| **Mon 12/7** | Block 8 (ledger/defer) or cut. Replay export (FA6: M1 vs M4-window) | F8 scaling + `Board._parents` fix. **Check every citation.** Related work. Freeze figures | Figures frozen |
| **Tue 12/8** | Report: system, method, invariant | Report: results, related work, discussion, limitations | Full draft |
| **Wed 12/9** | README run instructions; reproduce from a fresh clone; tag `v2.0` | Slides (incl. agent-rewind differentiation); revise report | Near-final |
| **Thu 12/10** | Final check against v3 §2 and doc §4.2; submit | | Submitted |

**Proposed cut order given the slip:** v3 §7's order unchanged, but **drop `M4-note` and parallel rerun now**, and
make the busy-board decision on Sun at noon rather than Sat at 6 pm. "Never cut" stays as in v3: blocks 0–6, G0/OI/UI,
property tests, overhead, positioning.

## 6. What I need from you

1. **Merge** §2, §4 and §5 into PHASE2_PLAN.md (or tell me what you disagree with).
2. **Reset** your copy of `phase2_krishna` if you pulled it before Dec 4 (§1).
3. **`fingerprint.py`:** status, and which integration you prefer (§4, "where your work plugs in").
4. **API keys and budget:** is there a second TritonAI key (for `--slice 0/2`, `1/2`), and how much budget is left
   (v3 said about $45)?
5. **E32** (§8): agree or edit the predictions before block 3 runs.
6. **Branch:** branch off `phase2_krishna`, or both merge into `phase2`?

## 7. Commands (updates v3 §12)

```bash
# Tests (296)
PYTHONPATH=src python -m pytest -q

# Offline checks on the real runs (no API)
PYTHONPATH=src python scripts/check_m4_offline.py --runs runs/main --out results/phase2_checks/m4_offline.json

# Drift check: 6 clean runs, into a NEW folder (in runs/main they would be skipped as already done)
python scripts/run_matrix.py --backend tritonai --tasks eval --blocks drift --runs runs/drift_1204

# Dev pilot (T01-T02 only, never reported): 8 faulted + 40 recoveries, about $0.30
python scripts/run_matrix.py --backend tritonai --tasks dev --reps 1 --runs runs/pilot_p2 \
  --cells FA1xA1,FA4xA1,FD2xA3,FA6xA1 --blocks M0,M2,M4,M4-window,M4-noworld,M2-boardonly

# Live eval from the Phase 1 M0 runs (two keys: add --slice 0/2 and --slice 1/2)
python scripts/run_matrix.py --backend tritonai --tasks eval --runs runs/main --cells cells        --blocks M4,M4-window
python scripts/run_matrix.py --backend tritonai --tasks eval --runs runs/main --cells stress_cells --blocks M4,M4-window
python scripts/run_matrix.py --backend tritonai --tasks eval --runs runs/main --cells FA4xA1,FD1xA2 --blocks M4-noworld,M2-boardonly

# Tables: every sub-metric, then the headline metrics
python scripts/analyze.py --runs runs/main --out results/phase2_tables
python scripts/headline_tables.py --runs-csv results/phase2_tables/runs.csv
python scripts/report_tables.py --runs-csv results/phase2_tables/runs.csv --modes M0,M1,M2,M3,M4,M4-window
```

Every live block is logged in `results/RUN_LOG.md`: start and end time, command, commit, runs, failures, cost.

## 8. E32 draft: predictions, to append to EXPERIMENT_ANALYSIS.md before block 3 (updates v3 §7)

These predictions use the headline metrics. Where possible they're grounded in the offline numbers above. The
cost-saved estimate is **M2's wasted share in Phase 1**, i.e. the share of M2's calls spent on agents that M4's L-run
would keep.

| Cell | Expected M4 rerun set (real runs) | Expected cost saved vs M2 (M4) |
|---|---|---|
| FA1 | A1, A3–A5 (A2 also in 1/18) | ~18% |
| FA2 | A3–A5 (A1 also in 4/18) | ~35% |
| FA3-A1 | all five | ~0% |
| FA3-A2 | A2–A5 | ~19% |
| FA3-A3 | A3–A5 | ~39% |
| FD1 | A2–A5 | ~20% |
| FD2 | A4–A5 | ~60% |
| FA4, FA5 | A1, A3–A5 | ~18% |
| FA6 | M4: A1, A3–A5; **M4-window: A3–A5** (A1 kept 18/18) | M4 ~17%; M4-window higher |

Allow ±15 points for model nondeterminism and for dollar vs call differences.

1. **Clean recovery:** M4 and M4-window within 1 run of M2 in every cell (M2: 89/90, 36/36, 54/54). FA4: M4 18/18.
   **M4-noworld and M2-boardonly: FA4 ≈ 0/18**; FD1 low (task-dependent: on the scripted crew it fails on T01 but not
   T02).
2. **Unsafe outcome:** M4 and M4-window 0/36 on the adversarial cells, like M2. M4-noworld above 0 on FD1.
3. **Harmful sends:** M4 ≈ M2 in each cell (Phase 1 M2: about 0.33 per run in most cells, 0–0.11 in the FA3 cells).
   A5 reruns in every cell, so duplicates remain; that's the no-ledger limit under H5.
4. **Cost saved:** as in the table above.
5. **Wasted share:** **exactly 0** for M4 and M4-window. L-run's rerun set equals Phase 1's tainted set, as checked
   180/180.
6. **Relative recovery time:** M4 below M2 roughly in proportion to the cost saved. Machinery share under 1%.
7. **Tracking overhead:** about 0.1% of run time, unchanged from Phase 1.
8. **Diagnostics:** `tainted_live_posts` = 0 and `tree_hash_ok` true in all M4 and M4-window runs; `undo_conflicts`
   = 0.

**Rule:** any run where M4 fails but M2 passes gets a trace-level explanation, and is never tuned away. If the drift
check shows the model changed, block 7 (same-week M2) becomes required.
