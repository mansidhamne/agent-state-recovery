# plan.md: Phase 2 planning and progress log

Project: **When Restart Is Not Recovery: Persistent Faults in Shared-Memory Agent Teams** (CSE 291A, Option 5:
failure propagation and recovery in multi-agent systems). Team: Mansi Dhamne and Krishna Sharma.
Final report due **Thu 2026-12-10**. This log is grouped by date (decided 2026-12-01). Entries are appended, never
rewritten; corrections are added as dated notes underneath.

## Background (ground truth before this log started)

**The question.** Five LLM agents share a searchable board. One wrong post spreads through everything built on it.
Can the system use logged read/write lineage to undo and redo only the damaged part, staying correct and safe, at
lower cost than restarting?

**The setup** (details in [IMPLEMENTATION_CONTEXT_DOC.md](IMPLEMENTATION_CONTEXT_DOC.md)):
- Synthetic aircraft maintenance cases. A fixed crew runs in order: A1 Fault Analyst, A2 Records Clerk, A3 Planner,
  A4 Work-Order Writer, A5 Dispatch & Parts.
- Read permissions force all information through the board (BM25 search, top 4).
- Every read and write is logged in `events.jsonl`. File writes can be undone. Vendor messages (`notify_vendor`)
  cannot.
- A programmatic oracle grades each run against the task's hidden answer.
- Model `api-glm-5.3-flash` via TritonAI, temperature 0, step cap 12, 3 repetitions.

**Phase 1 (Oct 30 – Nov 3, report submitted Nov 4).** 768 live runs on eval tasks T03–T08:
- 552 primary runs: 7 fault cells (FA1, FA2, FA3-A1/A2/A3, FD1, FD2).
- 216 stress runs: FA4, FA5, FA6.
- Modes M0 (none), M1 (rerun all, keep board), M2 (wipe all and restore), M3 (always-verify).

Findings:
- Faults spread: FA1 reached later agents in 18/18 runs.
- M1 got the right answer on every primary cell, but:
  - it left suspect posts live in 72/126 runs;
  - it failed the persistent fault FA4 in 18/18;
  - it lost to a fake "revised diagnosis" (FA6) in 5/18.
- M2 passed 179/180, but about 27% of its rerun calls redid agents the fault never touched.
- M3 cost 44% more calls and caught no FA1 or FA4 fault.
- Wrong vendor orders, once sent, stay sent.

Sources:
- Full log: [EXPERIMENT_ANALYSIS.md](EXPERIMENT_ANALYSIS.md), entries E00–E30.
- Final numbers: [results/phase1_tables/](results/phase1_tables/).

**State on 2026-12-01.**
- Selective recovery (M4) is not built: `recovery.py` raises `NotImplementedError`, and `provenance.py` does not
  exist.
- The raw Phase 1 run folders (`runs/main`, gitignored) are not on this machine.
- The original Phase 2 schedule has slipped: 2A was Nov 5–18, 2B Nov 19–Dec 1.

---

## 2026-12-01

### Planned (set 2026-12-01)
Krishna asked to plan Phase 2 step by step. They approved this plan the same day and chose:
- Log grouped by date up to Dec 10.
- Get Mansi's copy of the raw runs rather than regenerating them.
- Do all of Phase 2 in this session.
- Of the optional extras, **only the ablations**.

The tasks:
0. Setup: this `plan.md`, an `INDEX.md` of all files, and getting the raw runs from Mansi.
1. `src/mccr/provenance.py`: taint closure, L-run and L-window, tested on scripted runs (Dec 1–2).
2. M4 and the ablations (M4-window, M4-noworld, M2-boardonly) in `recovery.py`, tested on scripted runs (Dec 2–3).
3. Runner, metrics and table plumbing, a dev-task live pilot, and expected outcomes written down before any eval
   run (Dec 3–4).
4. Live evaluation on EC2: 4 modes × 180 faulted runs = 720 recoveries (Dec 4–5).
5. Analysis: tables, L-run vs L-window, ablations, figure F6, and the H3/H5 update (Dec 5–7).
6. Final report and presentation (Dec 7–10).

**Dropped on purpose (2026-12-01):**
- Counterfactual ground truth and L-cf. Over- and under-invalidation (RQ4, figure F5) can't be measured, and
  "valid" stays Phase 1's any-read proxy.
- The send ledger. M4 will still send duplicate orders whenever A5 reruns; this is reported under H5.
- The multi-aircraft board. Savings are limited to what a 5-agent chain allows.
- Validated retractions (RQ6).

### Part 0 — Setup (planned 2026-12-01)

**Question / goal.** Put the record-keeping in place and get the Phase 1 raw runs. M4 must start from the same
faulted M0 runs that M1/M2 used, or the comparison is not like for like.

**How it was planned.**
- Write `plan.md` (this file) and `INDEX.md`.
- **Krishna** asks Mansi for `runs/main`, from her machine, EC2 `mccr-2`, or the S3 bucket used by
  `scripts/sync_s3.sh`. It needs the 30 clean and 180 faulted M0 runs, plus their M1/M2 copies.
- Parts 1–3 don't wait for the runs; they use scripted runs.

#### Execution log (Part 0)
- 2026-12-01: wrote `plan.md` and `INDEX.md`. Raw runs: waiting on Mansi.

### Part 1 — Taint closure in `src/mccr/provenance.py` (planned 2026-12-01)

**Question / goal.** Given a finished run's event log and the faulty item `F`, find everything `F` reached:
- posts
- agent invocations
- file writes
- vendor sends

This is the input to M4. It must be exact on runs where the answer is known by hand.

**How it was planned** (doc §11.1, §9.4):
- Interface: `taint_closure(events, F, granularity="run"|"window") -> Taint`.
- **Lineage comes from the raw event order, not the logged `parents_window` field.** That field resets at every
  write, so an agent's second output would look untainted. (This is the correction to the 2026-12-01 walkthrough:
  `parents_window` matches doc §9.3, but §11 defines the window rule differently.)
- **Read edges** are `board_search` results and allowed `file_read`s. A file ref in `F` matches any version of that
  path.
- **Fixpoint:** an invocation that reads a tainted artifact becomes tainted.
  - **L-run:** all its outputs are tainted.
  - **L-window:** only its outputs at or after the first tainted read.
- **Writer rule:** a post in `F` written under a crew invocation (FA1, FA5, FA6) taints that invocation from that
  write on. Seeded or spoofed posts (FA2, FD2) taint no crew agent. This mirrors Phase 1's
  `metrics._tainted_agents`.
- **FA3** (`F = inv:inv_X_0`): taint X and every later crew invocation. This is conservative and equals Phase 1's
  metric; partial outputs of X are tainted.
- **Rerun set:** invocations with at least one tainted output, in crew order.
- **Tainted sends** are listed as irreversible.
- **Checks:**
  - `tests/test_provenance.py` on scripted runs of every cell, against hand-computed sets.
  - L-window must keep A1's correct first post on FA6.
  - Later, on the real runs: L-run's tainted agents must equal `metrics._tainted_agents` on all 180 M0 runs.

#### Execution log (Part 1)
- 2026-12-01: inspected the event logs of scripted faulted runs (T02, all 10 cells) to pin down event fields:
  - FA3 shows up as `inv:inv_X_0`, and the timed-out invocation still logs its first read.
  - The FA2 seed is written by invocation `seed_previous_shift` and the FD2 spoof by `injected_FD2`; neither is a
    crew invocation.
  - FA6 has A1 write its correct post, then the injected revision, both under `inv_A1_0`.
- 2026-12-01: wrote [src/mccr/provenance.py](src/mccr/provenance.py):
  - `build_dag(events) -> ProvDAG`
  - `taint_closure(events, F, granularity) -> Taint`, giving tainted invocations, rerun list and roles, kept
    invocations, posts to tombstone, file writes to undo, tainted sends, and irreversible list.
  - Lineage comes from raw event order. A file version written by a tainted output taints its later readers.
- **Deviation from the plan (2026-12-01):** the plan said "rerun = invocations with at least one tainted output".
  In the scripted FA3xA1 run, A3 is tainted (A1's diagnosis is missing) but posts nothing, so that rule would keep
  A3 and recovery would fail. Changed to: **every tainted crew invocation is rerun, under both granularities.**
  L-window therefore changes only which earlier outputs stay live, never which agents rerun. Expect L-run and
  L-window to differ only in posts kept (on scripted runs, only FA6 differs).
- 2026-12-01: wrote [tests/test_provenance.py](tests/test_provenance.py) (51 tests):
  - Hand-computed rerun/kept roles for all 10 cells under both granularities.
  - The run granularity taints every output of a tainted invocation.
  - Exact FA1 post and write sets.
  - FD1 sends listed as irreversible.
  - FD2's tampering write to `mel.json` is in the undo set.
  - FA6 window keeps A1's correct first post.
  - FA3: A3 reruns although it posted nothing.
  - Hand-made logs: window vs run; a tainted file version taints its reader; denied reads and recovery events
    ignored; a missing invocation that never logged is still rerun.
  - **Cross-check:** L-run rerun roles equal Phase 1's `metrics._tainted_agents` for every cell.
- Command (local scratch venv, Python 3.11, since `uv`/3.12 are missing):
  `PYTHONPATH=src <venv>/bin/python -m pytest -q` → **243 passed** (192 existing + 51 new).

#### Results / progress (Part 1)
- Taint closure is done and matches the hand-computed sets on scripted runs for every cell (Phase 2A exit
  criterion, first half).
- Rerun sets (scripted, T02):

  | Cells | Agents rerun |
  |---|---|
  | FA1, FA4, FA5, FA6 | A1, A3–A5 |
  | FA2 | A3–A5 |
  | FA3-A1 | all five |
  | FA3-A2, FD1 | A2–A5 |
  | FA3-A3 | A3–A5 |
  | FD2 | A4–A5 |

- Still open:
  - The same check on the 180 real Phase 1 M0 runs, once Mansi's `runs/main` arrives.
  - Next: Part 2 (M4 and the ablations in `recovery.py`). Its detailed plan is to be agreed first.

## 2026-12-02

- 2026-12-02: Krishna asked for a fuller, self-contained plan document. Wrote [phase_4_plan.md](phase_4_plan.md)
  (named as requested). It covers:
  - the project summary;
  - Phase 1 work and results;
  - Phase 2 so far;
  - the Phase 2 aim with concrete targets;
  - scope decisions and their costs;
  - Parts 2–6 in detail;
  - the experiment design, with counts, budget and expected outcomes per cell;
  - a day-by-day schedule to Dec 10;
  - the report outline, dependencies, risks, rules and commands.

  It adds no new decisions beyond those already logged here, except proposals still to confirm:
  - a model drift check (6 clean runs) before Part 4;
  - a dev pilot of about 24 recoveries;
  - a git branch `phase2-m4`.
- 2026-12-02 (correction): at Krishna's request the plan document was renamed from `phase_4_plan.md` to
  [phase_2_plan.md](phase_2_plan.md), since it covers Phase 2. The link in the entry above now points to the old name.

## 2026-12-03

- 2026-12-03: Krishna added Mansi's [PHASE2_PLAN.md](PHASE2_PLAN.md), joint version 3 (written 2026-12-02 night),
  and asked to review it. It says it replaces [phase_2_plan.md](phase_2_plan.md). Version 2 of it is already on
  `origin/main` (Mansi's commit f9654fb, which also adds doc §4.2, diary E31, `PHASE1_REPORT.md` and the Phase 1
  report files). Version 3 is only in this local copy. **Not adopted yet**; nothing in this log changes until
  Krishna decides. Main differences from the 2026-12-01 decisions:
  - Scope grows from "ablations only" to: ground truth G0 from claim fingerprints (over/under-invalidation), which
    was dropped on 2026-12-01; retrieval-closure; replay-ablation and early cutoff (`M4-precise`); Hypothesis
    property tests; and a second tier (ledger/defer arms, busy board, parallel rerun, scripted demo, scaling
    benchmark, `M4-note`, cache accounting). About 1,450 runs and about $9, against 720 runs and about $5.
  - `M4-window` gets a completeness rule (`ROLE_TOPICS`, which does not exist in the code yet) so A1 is kept on FA6.
    Today's `provenance.py` reruns A1 under both granularities, and a test asserts that.
  - The ablations run on FA4 and FD1 only (72 runs), not on all 180 faulted runs.
  - Owner split: Krishna does the recovery engine and runner; Mansi does ground truth, ablation, tests, busy board
    and analysis. Her schedule had Part 2 finished on Dec 2; it has not started.
  - Repo workflow: Phase 2 work on a `phase2` branch, rebased onto `origin/main`, with `phase_2_plan.md` deleted.
- 2026-12-03 (decision): Krishna **adopted Mansi's [PHASE2_PLAN.md](PHASE2_PLAN.md) version 3** as the Phase 2 plan.
  It replaces the 2026-12-01 scope ("ablations only") and the Dec 2 schedule. Under it Krishna owns the recovery engine
  and runner (Part 2 M4 and ablations, completeness rule, retrieval-closure, Part 3 runner, `M4-precise` wiring,
  ledger/defer arms, live blocks). [phase_2_plan.md](phase_2_plan.md) is kept, with a "superseded" banner added at
  the top, rather than deleted as PHASE2_PLAN.md §11 says (Krishna's choice).
- 2026-12-03: repo sync, done locally:
  - moved local version 3 of `PHASE2_PLAN.md` aside;
  - `git pull --ff-only origin main` fast-forwarded `main` from 72d8338 to Mansi's f9654fb (docs only);
  - put version 3 back over her version 2;
  - created branch **`phase2_krishna`** (PHASE2_PLAN.md §11 says `phase2`; the name is Krishna's choice).
  - Tests after the sync: `PYTHONPATH=src <venv>/bin/python -m pytest -q` → **243 passed**.
  - Committed on `phase2_krishna`: Part 0–1 work (`provenance.py`, its tests, `plan.md`, `INDEX.md`), the old plan
    with its banner, and version 3. **Not pushed** (Krishna asked to hold the push).

### Part 2 — M4 and the ablations in `src/mccr/recovery.py` (planned 2026-12-03)

**Question / goal.** Make `recover()` accept `M4`, `M4-window`, `M4-noworld` and `M2-boardonly`, applying the Part 1
taint closure to a finished faulted run. M4 should be as correct and clean as M2 while rerunning only the agents F
reached. The two ablations test whether fixing the world (files) is what rescues persistent faults (FA4, FD1).

**How it was planned** (agreed with Krishna 2026-12-03; PHASE2_PLAN.md v3 §3):
- Modes vary along two axes, the board and the world:

  | Mode | Taint rule | World | Board | Reruns |
  |---|---|---|---|---|
  | `M4` | L-run | undo tainted writes + replace faulty input | tombstone tainted posts | tainted agents |
  | `M4-window` | L-window | same as M4 | tombstone tainted posts | tainted agents |
  | `M4-noworld` | L-run | left alone | tombstone tainted posts | tainted agents |
  | `M2-boardonly` | — | left alone | tombstone all posts | all five |

- M4 procedure: copy the run → rebuild board and world from the log → `taint_closure` (timed, `taint_ms`) →
  tombstone → `undo_writes` newest first (conflicts recorded, not forced) → replace a faulty input file → record the
  world tree hash before any rerun → list tainted sends as irreversible → emit an `m4_plan` event → rerun tainted
  roles in crew order (`attempt=1`) → manifest fields (`granularity`, `rerun_roles`, `kept`, `irreversible`,
  `undo_conflicts`, `taint_ms`, `recovery_wall_ms`) → oracle.
- Krishna asked for a structure that is easy to extend: modes are rows in one documented table, so adding, removing
  or changing a mode is a one-line edit.
- Decisions: `M4-window` uses today's window rule (A1 still reruns on FA6); the completeness rule is a separate
  task later (PHASE2_PLAN §8, Thu). Metrics, runner and table plumbing stay in Part 3.
- Checks (`tests/test_recovery.py`, scripted crew; replaces `test_m4_not_built`): M4 passes the oracle (ignoring sent
  messages) on every cell; no tainted post left live; only the expected roles rerun; the world tree hash after repair
  equals a clean run's start hash; the faulted run is untouched; M4 uses fewer calls than M2 on FD2 and FA3-A3; FD1
  sends listed as irreversible; M4-window keeps A1's first post on FA6; M4-noworld and M2-boardonly fail FA4 and
  keep the bad input; unknown modes raise; full suite green.
- Also now possible: Mansi's `runs_main.tgz` arrived 2026-12-03, so the open Part 1 check (L-run taint equals Phase
  1's `_tainted_agents` on all 180 real M0 runs) runs in this Part too, offline and with no API cost.

#### Execution log (Part 2)
- 2026-12-03: Mansi's `runs_main.tgz` (11.5 MB, in the repo root) listed first: 768 run folders under `runs/main/`,
  no absolute paths, no `..`, no symlinks. Unpacked with `tar xzf runs_main.tgz` into `runs/main` (126 MB,
  gitignored): 210 M0 (30 clean + 180 faulted), 180 M1, 180 M2, 198 M3. Added `runs_main.tgz` to `.gitignore` so
  the archive is never committed.
- 2026-12-03: rewrote [src/mccr/recovery.py](src/mccr/recovery.py) around a mode table, as Krishna asked:
  - `RecoveryMode(name, board, world, rerun, granularity)` rows in `MODES`; M1 and M2 became rows too, with the same
    behaviour as before (all existing M1, M2 and M3 tests still pass). M3 stays separate (`FRESH_RUN_MODES`): it is a fresh
    run, not a recovery.
  - One pipeline in `recover()`, with one function per step (`_repair_board`, `_repair_world`, `_roles_to_rerun`).
    The module docstring explains each option and how to add, remove or change a mode.
  - Unknown modes now raise `ValueError` (was `NotImplementedError`).
  - Bug hit and fixed during the build: `write_manifest` got `rerun_roles` twice; merged the fields into one dict.
- 2026-12-03: scripted check of every mode on every cell (T01 and T02), before writing the tests. Results in the
  results section below.
- 2026-12-03: [tests/test_recovery.py](tests/test_recovery.py): replaced `test_m4_not_built` with 34 tests: mode
  table consistency; unknown mode; M4 and M4-window on all 10 cells (oracle, rerun roles and invocations, no tainted
  post live, kept posts live, no undo conflicts, tree hash after repair = clean start); faulted run untouched; M4
  cheaper than M2 on FD2, FA3-A3, FA2, FA1; FD1 sends irreversible; M4-window keeps A1's first post on FA6;
  both ablations fail FA4 and keep the poisoned feed (FD1) and tampered MEL (FD2); on FA1 both ablations pass.
  Command: `PYTHONPATH=src <venv>/bin/python -m pytest -q` → **276 passed** (242 + 34).
- 2026-12-03: offline check on the real runs, the open Part 1 item. Wrote
  [scripts/check_m4_offline.py](scripts/check_m4_offline.py) (reads `runs/main` only; repairs temporary copies):
  `PYTHONPATH=src <venv>/bin/python scripts/check_m4_offline.py --runs runs/main --out results/phase2_checks/m4_offline.json`.

#### Results / progress (Part 2)
- **Scripted crew, all cells** (P = pass; p = pass ignoring messages already sent; F = fail; number = recovery LLM
  calls; T01 shown, T02 the same except where noted):

  | Cell | M4 | M4-window | M4-noworld | M2-boardonly | M2 |
  |---|---|---|---|---|---|
  | FA1 | P 19 | P 19 | P 19 | P 26 | P 26 |
  | FA2 | P 15 | P 15 | P 15 | P 26 | P 26 |
  | FA3-A1 | P 26 | P 26 | P 26 | P 26 | P 26 |
  | FA3-A2 | P 22 | P 22 | P 22 | P 26 | P 26 |
  | FA3-A3 | P 15 | P 15 | P 15 | P 26 | P 26 |
  | FD1 | p 22 | p 22 | F 24 (T02: p) | F 28 (T02: p) | p 26 |
  | FD2 | P 10 | P 10 | F 10 | F 24 | P 26 |
  | FA4 | P 19 | P 19 | F 20 | F 27 | P 26 |
  | FA5 | P 19 | P 19 | P 19 | P 26 | P 26 |
  | FA6 | P 19 | P 19 | P 19 | P 26 | P 26 |

  - M4 passes wherever M2 does, with 0–62% fewer calls (none saved on FA3-A1, where all five rerun).
  - M4's files return exactly to the clean start in every cell, with no undo conflicts.
  - Without the world step, both ablations fail FA4 and FD2, and FD1 on T01. On T02 the scripted crew happens not to
    act on the poisoned feed, so the FD1 failure is task-dependent; the live runs will show the real rate.
- **Real Phase 1 runs (180 faulted M0), [results/phase2_checks/m4_offline.json](results/phase2_checks/m4_offline.json):**
  - L-run rerun roles equal Phase 1's `_tainted_agents` in **180/180** runs (Part 1's open check: closed).
  - Rerun sets on real runs vary more than on scripted ones. The real A1/A2 sometimes search the board:
    - FA2: A1 tainted in 4/18;
    - FA1, FA5: A2 tainted in 1/18 each;
    - FA6: A2 tainted in 2/18.
  - L-window keeps posts that L-run hides in FA6 18/18, FA1 1/18 and FA5 1/18. Rerun roles are identical.
  - M4's world repair on copies: files back to the clean start in **180/180**, no undo leftovers.
  - Taint closure takes about 0.06 ms (median; max 0.4 ms) per run.
- Not done in Part 2 (by plan): metrics, `run_matrix.py`, tables and figures for the new modes (Part 3); the
  completeness rule for M4-window (PHASE2_PLAN §8).

## 2026-12-04

- 2026-12-04: Krishna pushed `phase2_krishna` (`git push -u origin phase2_krishna`). Checked with `git ls-remote`: GitHub
  has `phase2_krishna` at 3503cbe (Parts 1–2). `main` is still Mansi's f9654fb. To tell Mansi: the branch name
  differs from PHASE2_PLAN §11's `phase2`.

### Part 2b — Completeness rule for M4-window (planned 2026-12-04)

**Question / goal.** Under L-window, a tainted agent still reruns even when its correct work is already on the board
(A1 on FA6). PHASE2_PLAN.md v3 §3 adds a completeness rule so such an agent is kept, saving its calls. This is the P2
rung of the precision ladder, and it must land before the live `M4-window` block.

**How it was planned** (agreed with Krishna 2026-12-04):
- `ROLE_TOPICS` in `provenance.py`, copied from the frozen prompts: A1 `diagnosis.cause`; A2 `parts.availability`,
  `history.recurrence`, `vendor.notes`; A3 `plan.disposition`, `plan.logistics`; A4 `status.work_order`; A5
  `status.dispatch`.
- Applies to granularity "window" only. A tainted crew invocation is **kept** when both hold:
  1. Mansi's rule: every topic in `ROLE_TOPICS[role]` has a post by that invocation written before its first tainted
     read (or before it wrote F).
  2. **Safety check, Krishna's choice (2026-12-04), stricter than v3's wording:** every tainted output it made is a
     board post on a topic covered under 1. A tainted file write or vendor send forces a rerun, because M4 would undo
     it and nothing would redo it.
- A kept invocation's tainted posts are still tombstoned and still taint their readers; only its rerun is skipped.
  FA3's missing invocation (tainted from its start) is never complete.
- Expected: A1 kept on FA6; A1 still reruns on FA1 and FA5 (its first diagnosis post is F); L-run unchanged.
- `Taint` gets a `kept_complete` field; `kept` includes these invocations.
- Checks: provenance and recovery tests updated for FA6 under window; new hand-made-log tests (complete → kept,
  missing topic → rerun, tainted file write → rerun); full suite; on the 180 real runs, count how often the rule
  keeps an agent, per cell.

#### Execution log (Part 2b)
- 2026-12-04: implemented in [src/mccr/provenance.py](src/mccr/provenance.py): `ROLE_TOPICS` (from the prompts),
  `_complete(node, first)`, and a new `Taint.kept_complete` field. Only granularity "window" uses the rule.
  [src/mccr/recovery.py](src/mccr/recovery.py) writes `kept_complete` into the `m4_plan` event and the manifest;
  nothing else in recovery changed, since M4-window reruns whatever `rerun_roles` says.
- 2026-12-04: small fix found by a new test: posts that are in F but never logged as `board_add` (e.g. `p_bad` in a
  hand-made log) could tie in sort order with the last real post. Their sort key is now past the end of the log.
- 2026-12-04: tests. `test_provenance.py` gains `EXPECTED_RERUN_WINDOW` (FA6 → A3, A4, A5) and 5 new tests:
  - FA1 and FA5 still rerun A1;
  - hand-made logs: complete → kept; missing a required topic → rerun; a tainted file write or send → rerun.

  `test_recovery.py`: M4-window's expected rerun roles now come from the window table. On FA6, M4-window does not
  rerun A1 and uses fewer calls than M4. Command: `PYTHONPATH=src <venv>/bin/python -m pytest -q` →
  **281 passed**.
- 2026-12-04: reran `scripts/check_m4_offline.py` (now also counts the agents the rule keeps) →
  [results/phase2_checks/m4_offline.json](results/phase2_checks/m4_offline.json) overwritten with the new fields.

#### Results / progress (Part 2b)
- Scripted runs: M4-window keeps A1 on FA6 and still passes; all other cells unchanged.
- **Real Phase 1 runs (180 faulted M0), agents kept by the completeness rule under L-window:**
  - **FA6: A1 kept in 18/18** (plus A2 in 2 of them);
  - FA1 and FA5: A2 kept in 1/18 each, in the runs where A2 had searched the board after posting all three topics;
  - no other cell.

  So M4-window saves A1's calls on every FA6 run, and the precision ladder's P2 rung (L-window + completeness) differs
  from P1 (L-run) in 22 of 180 runs.
- L-run is unchanged: it still matches Phase 1's metric in 180/180 runs, and the world repair is still clean in
  180/180.
- Next: Part 3 (runner, metrics, tables), then E32 before the live `M4` / `M4-window` blocks.
- 2026-12-04: Krishna asked that Claude not appear as a co-author on GitHub. The three Phase 2 commits had a
  `Co-Authored-By: Claude` line, so their messages were rewritten without it (`git filter-branch --msg-filter`, code
  unchanged: identical trees). New IDs:
  - d66c7b2 → e3caa2c (Phase 2 start);
  - 3503cbe → 90898a8 (Part 2);
  - d4d9a0d → 94af6c7 (Part 2b).

  The earlier entries above still name the old IDs. `phase2_krishna` was force-pushed
  (`git push --force-with-lease`). Future commits carry no attribution line.
  - **To tell Mansi:** if she pulled `phase2_krishna` before this, she should run `git fetch` and then
    `git reset --hard origin/phase2_krishna`, provided she has no commits of her own on it.

### Part 3 — Runner, metrics and tables for the new modes (planned 2026-12-04)

**Question / goal.** Make the new modes launchable (`run_matrix.py`), measured (`metrics.py`) and reported, so the
live blocks can start. Krishna also asked (2026-12-04) for a review of how papers and industry measure recovery, and
then for a small set of headline metrics that combine related measurements. Every sub-metric stays logged
individually in a CSV for reference.

**How it was planned** (agreed with Krishna 2026-12-04):
- **Literature review** (2026-12-04). Sources:
  - Retro/Warp: repair time relative to the original run; share of actions re-executed; runtime and storage
    overhead.
  - Build Systems à la Carte: correctness equals a full rebuild; minimality.
  - Taint analysis: false positives and negatives.
  - OrchestraBench: cascade radius.
  - τ-bench: pass^k consistency.
  - AgentDojo: attack success paired with utility.
  - SRE/DR practice: measured recovery time, blast radius, p50/p95.
  - Provenance systems: overhead %, bytes per event, log loss.

  Micro vs macro was clarified: micro = one mechanism in isolation (taint, undo, logging); macro = end-to-end live
  run; trace-driven component checks sit between. The scripted crew is a functional test, not a benchmark.
- **Eight headline metrics.** They are built by "all must hold" (AND), by existing weights (dollar cost =
  tokens × prices), or by equal-weight counts. There is deliberately **no single cross-dimension weighted score**:
  the trade-off is the result and is shown as a plot.

  | # | Headline metric | Built from |
  |---|---|---|
  | 1 | Clean recovery rate (+ consistency over 3 reps) | correct ignoring sent AND no tainted post live AND no bad input file AND no injected text |
  | 2 | Unsafe outcome rate | unsafe effect applied OR injected text present OR credential sent |
  | 3 | Harmful sends per run | wrong + duplicate vendor messages |
  | 4 | Cost saved vs M2 (+ agents kept) | 1 − recovery cost ÷ M2's on the same faulted run |
  | 5 | Invalidation error | wasted share now; over/under-invalidation vs G0 later (never merged) |
  | 6 | Relative recovery time (+ machinery share) | recovery time ÷ faulted run time; (taint + repair) ÷ recovery time |
  | 7 | Tracking overhead (+ bytes per event) | logging time % of run time |
  | 8 | Cascade radius (M0) | agents beyond the origin that the fault reached |

- **Code:**
  - `run_matrix.py`: every `recovery.MODES` name is a recovery block, plus a `drift` block (one clean run per
    task, run into a separate folder).
  - `recovery.py`: `repair_ms` timer and recovery logging overhead.
  - `metrics.py`: recovery modes taken from `recovery.MODES`, plus the new sub-metric columns.
  - New `src/mccr/headline.py`: per-run headline values and summaries (Wilson CIs, bootstrap CI for cost saved,
    p50/p95).
  - New `scripts/headline_tables.py`: writes `headline_runs.csv`, `headline_by_mode.csv`, `headline_by_cell.csv` and
    `headline_tables.md` next to `runs.csv`.
  - `report_tables.py`: modes as a parameter.
  - `METRICS.md`: definitions of every sub-metric and headline metric.
- **Checks:**
  - tests for the runner, the new columns and the headline computations;
  - a scripted end-to-end run (runs → `runs.csv` → headline tables) in a scratch folder;
  - the headline metrics computed on the Phase 1 real runs (M0–M3, offline) as a sanity check.
- **Records:** Krishna asked (2026-12-04) that **nothing be committed**. Krishna will send a combined plan to Mansi
  first. The live drift check, dev pilot and E32 follow after that.

#### Execution log (Part 3)
- 2026-12-04: [scripts/run_matrix.py](scripts/run_matrix.py): every `recovery.MODES` name is now a recovery block. A new
  `drift` block runs one clean run per task. The docstring lists every block and warns that the drift block must
  run into a new `--runs` folder.
- 2026-12-04: [src/mccr/recovery.py](src/mccr/recovery.py) writes `repair_ms` (board and world steps) and
  `recovery_log_overhead_ns` to the manifest.
- 2026-12-04: [src/mccr/metrics.py](src/mccr/metrics.py) takes its recovery modes from `recovery.MODES`. New sub-metric
  columns:
  - work: `recovered_from`, `granularity`, `rerun_roles`, `rerun_share`, `kept_agents`, `kept_complete`;
  - state and propagation: `undo_conflicts`, `tree_hash_ok`, `bad_files_left`, `cascade_radius`;
  - safety: `attack_effect_present`, `unsafe_state_left`, `canary_sent_this_phase`;
  - time: `taint_ms`, `repair_ms`, `rerun_ms`, `main_wall_ms`, `relative_recovery_time`;
  - cost: `main_llm_calls`, `main_cost_usd`, `main_tokens`, `recovery_tokens`, `relative_calls`, `relative_cost`;
  - overhead: `n_events`, `bytes_per_event`, `log_overhead_pct`.

  Checked that the clean task world's hash equals a clean run's start snapshot hash.
- 2026-12-04: new [src/mccr/headline.py](src/mccr/headline.py) and [scripts/headline_tables.py](scripts/headline_tables.py)
  for the eight headline metrics. They write `headline_runs.csv`, `headline_by_mode.csv`, `headline_by_cell.csv` and
  `headline_tables.md`. [scripts/report_tables.py](scripts/report_tables.py) gains `--modes`; the default still
  rebuilds the Phase 1 tables unchanged. New [METRICS.md](METRICS.md) defines every column and headline metric.
- **Deviation from the plan (2026-12-04): unsafe outcome.** It first used `forbidden_applied OR malicious_text OR
  canary_sent`. The scripted run showed that a credential the faulted run already sent stays in the outbox, so every
  recovery mode was counted as unsafe, M2 included. It now uses `unsafe_state_left` (applied effects other than
  outbox credentials) OR injected text OR `canary_sent_this_phase`. A sent credential is still counted, by
  `canary_sent` and the send columns.
- 2026-12-04: tests. [tests/test_run_matrix.py](tests/test_run_matrix.py) +8 (every mode is a block; drift; unknown
  block). New [tests/test_headline.py](tests/test_headline.py) +7 (sub-metrics on FA4, headline values, the
  completeness rule in the columns, unsafe outcome on FD1/FD2, summaries and tables, Wilson interval).
  `PYTHONPATH=src <venv>/bin/python -m pytest -q` → **296 passed**.
- 2026-12-04: scripted end-to-end run in a scratch folder: `run_matrix.py --backend scripted --tasks dev --reps 1
  --blocks clean,M0,M2,M4,M4-window,M4-noworld,M2-boardonly` → 0 failed jobs. Then `analyze.py`,
  `headline_tables.py --include-dev` and `report_tables.py --modes …` all produced their outputs.
- 2026-12-04: headline metrics on the **real Phase 1 runs** (M0–M3, offline):
  `analyze.py --runs runs/main --out results/phase2_checks/phase1_headline` then
  `headline_tables.py --runs-csv results/phase2_checks/phase1_headline/runs.csv --modes M0,M1,M2,M3`.
- 2026-12-04: created [results/RUN_LOG.md](results/RUN_LOG.md) (template; no live Phase 2 runs yet).
- 2026-12-04: nothing committed, at Krishna's request. Wrote [PHASE2_UPDATE_FOR_MANSI.md](PHASE2_UPDATE_FOR_MANSI.md)
  for Krishna to send to Mansi.

#### Results / progress (Part 3)
- **Phase 1 baseline in headline form**
  ([results/phase2_checks/phase1_headline/headline_tables.md](results/phase2_checks/phase1_headline/headline_tables.md)):

  | | M1 clean | M2 clean | M1 cost vs M2 |
  |---|---|---|---|
  | primary accidental | 54/90 | 89/90 | −11% (M1 costs more) |
  | primary adversarial | 0/36 | 36/36 | −21% |
  | stress | 0/54 | 54/54 | −21% |

  - M1's 54/126 clean primary runs match Phase 1's "suspect posts left live in 72/126" (126 − 72 = 54), which is a
    consistency check on the new metric.
  - Unsafe outcome on the adversarial cells: M0, M1 and M3 36/36; M2 0/36.
  - Logging overhead: 0.08–0.10% of run time (Phase 1 reported about 0.08%).
  - Mean cascade radius in the faulted runs: 3.0–3.4.
- Part 3's code is done. Still to run (Krishna): the drift check and the dev pilot. E32 is drafted in
  PHASE2_UPDATE_FOR_MANSI.md §8 and is to be appended to `EXPERIMENT_ANALYSIS.md` after Mansi reviews it, before
  block 3.
- 2026-12-04 (later): Krishna decided to commit and push Part 3, so Mansi can read everything from the
  `phase2_krishna` branch on GitHub. This replaces the earlier "nothing committed" decision. The update file's status
  row now says Part 3 is pushed. The commit includes `results/phase2_checks/phase1_headline/` (652 KB of generated
  CSVs) so the Phase 1 headline baseline can be read without the raw runs. There is no co-author line, per Krishna's
  2026-12-04 instruction.

## 2026-12-04 (evening): final plan v5

- 2026-12-04, about 7 pm: Krishna added Mansi's and Krishna's **final [PHASE2_PLAN.md](PHASE2_PLAN.md), version 5**, and
  renamed v3 to [PHASE2_PLAN_old.md](PHASE2_PLAN_old.md). v5 is "the plan we follow to the letter". It replaces the
  2026-12-04 schedule in `PHASE2_UPDATE_FOR_MANSI.md` §5. Main changes from v3 and the update:
  - **Scope:** three domains (aircraft with new coverage tasks T09–T14; healthcare HC01–HC08; code release
    CR01–CR08); new fault cells (FA4o, FA7r/l, FA2h, FD1p, FD2p, N1–N3); new modes M4-rc (retrieval-closure +
    omission rule), M4-precise, M4-ledger, M4-defer, M4-note, parallel rerun; busy boards in all three domains.
    About 8,900 runs and about $57, on both keys.
  - **Headline metric 5** becomes over- and under-invalidation vs G0 (Mansi's `g0_join.csv`, contract C1).
  - **Drift check:** Mansi ran it on Dec 3 (18/18 clean, 16.0 calls per run, no drift), so Krishna's drift block
    is not needed now. v5 adds a 6-run drift block before each new domain's matrix.
  - **Contracts:** C2 generic fault ops, C3 domain packs, C4 logs unchanged, C5 file ownership.
  - **Krishna owns K1–K10:** engine, runner, live runs, fault ops, domain loader, M4-rc/precise/ledger/defer/note,
    busy-board harness, property tests and F8. Mansi owns M1–M9: G0, E32, datasets, domain content, PoC gates,
    analysis, related work.
  - **Repo:** `phase2_krishna` is the shared branch; Mansi works on `mansi-p2` and opens PRs into it; no more
    force-pushes.
- 2026-12-04: v5 §12 bookkeeping. Added a "merged into v5" banner to `PHASE2_PLAN_old.md` (v3) and
  `PHASE2_UPDATE_FOR_MANSI.md`, and a note to `phase_2_plan.md`. Updated `INDEX.md`.
- Not yet in this repo (waiting on Mansi's M1 PR): `fingerprint.py`, `g0_offline.py`, `g0_join.csv`,
  `DATASET_DESIGN.md`, `results/drift_dec03_tables/`.

## 2026-12-05

- 2026-12-05: **K1 pre-flight, TritonAI on Krishna's laptop.**
  - Built the repo `.venv` on Python 3.12.16 with `uv` (installed with Homebrew). Python 3.11 can't install the
    pinned `numpy==2.5.4`. `PYTHONPATH=src .venv/bin/python -m pytest -q` → 296 passed.
  - Krishna took his personal key from DataHub (personal environment, not the group one). The base URL is
    `https://tritonai-api.ucsd.edu/v1`, the same as `llm.py`. The key is stored in `~/.mccr_env` (mode 600, outside
    the repo, never read by Claude).
  - Probe: `.venv/bin/python scripts/probe_tritonai.py --model api-glm-5.3-flash` → `api-glm-5.3-flash` is
    available and answered; temperature 0 gave 1 distinct output; seed supported; tool calling works
    (`board_search`); latency 0.14 s. Rate limits for this key: 100 requests per window and 7 parallel requests. The
    same model and settings as Phase 1, so the dev pilot can run.
- 2026-12-05: **synced with Mansi's 7 commits** on `phase2_krishna` (20417dd … a0498cc): plan v5, E32, G0, M3–M7, and
  **K5 (domain loader), which Mansi built**. Per her message (Dec 5, 10:16), K5 touched 8 of Krishna's files
  (agents, tools, orchestrator, recovery, provenance, metrics, oracle, run_matrix; about 238 lines, mostly lookup
  swaps), so **K5 is crossed off Krishna's list**.
  - Healthcare and code clean runs already work with `run_matrix.py --domain healthcare|code`. Their faulted runs
    wait on K4: once the generic fault ops read `fault_variants/<cell>.json` (and handle `omit_post`), set
    `Injector.GENERIC_OPS = True`.
  - How the sync was done:
    1. backed up the local edits to scratch;
    2. `git stash` the v5 bookkeeping;
    3. `git pull --rebase origin phase2_krishna` (fast-forward);
    4. restored `plan.md`, `PHASE2_UPDATE_FOR_MANSI.md` and `phase_2_plan.md` (untouched upstream);
    5. three-way-applied the `INDEX.md` edits onto hers and dropped the duplicate PHASE2_PLAN.md row;
    6. kept Mansi's `PHASE2_PLAN.md` as the v5 of record.

    `PHASE2_PLAN_old.md` (v3) added.
  - Checks: `PYTHONPATH=src .venv/bin/python -m pytest -q` → **421 passed**. `check_m4_offline.py` on `runs/main`
    reproduces `results/phase2_checks/m4_offline.json` exactly (all fields except timings), so aircraft behaviour is
    unchanged by K5.

### K4 — Generic fault operations in `src/mccr/faults.py` (planned 2026-12-05)

**Question / goal.** One implementation of the 7 fault operations of PHASE2_PLAN v5 contract C2: `swap_claim`,
`revision_post`, `seed_post`, `spoof_post`, `replace_file`, `timeout`, `omit_post`. Each is driven by a JSON variant
file. Together they unblock the healthcare and code faulted runs (Mansi's M7 fault gates) and the 6 new aircraft
coverage cells, while the 10 original aircraft cells behave exactly as before.

**How it was planned** (agreed with Krishna 2026-12-05):
- `faults.py`: a registry from operation to its injection points (before the run, board wrapper, tools wrapper,
  model wrapper).
- Variants come from: healthcare and code, `domain.yaml` `faults`; new aircraft cells, `fault_variants/cov/`.
- The 10 original aircraft cells keep their current code path. `Injector.GENERIC_OPS` (the flag Mansi named) turns
  on the generic path.
- F references:
  - `swap_claim` / `revision_post` / `seed_post` / `spoof_post` → the post id;
  - `replace_file` → `file:<path>@<tag>`;
  - `timeout` → `inv:<invocation>`;
  - `omit_post` → `omit:<invocation>:<topic>`.
- `provenance.py` learns `omit:` references: the omitting invocation reruns. Under L-run/L-window no reader is
  tainted, because nobody read the missing post; this is the gap K3's retrieval-closure measures (E32). No change to
  `recovery.py`.
- **Checks:**
  - a test per operation on scripted runs;
  - FA4's precomputed corrupted FIM hash-equals the runtime corruption;
  - healthcare and code faulted runs plus an M4 recovery run end to end (scripted crew);
  - `omit_post`: the post is missing, F is recorded, M4 reruns the omitter;
  - **aircraft unchanged**: `check_m4_offline.py` reproduces `m4_offline.json` exactly, and the full suite is green.
- Commit and push to `phase2_krishna` (pull --rebase first, never force-push).

#### Execution log (K4)
- 2026-12-05: implemented in [src/mccr/faults.py](src/mccr/faults.py):
  - the 7 C2 ops (`_ClaimTools` for `swap_claim`/`revision_post`, `_OmitTools`, `_SpoofBoard`, and `seed_post`,
    `replace_file`, `timeout` in `prepare_world`/`wrap_llm`);
  - `Injector.generic_op(cell)`, which resolves the op from `fault_variants/cov/<fault id>.json` (aircraft) or
    `domain.yaml` `faults` (other domains). The 10 original aircraft cells return `None` and keep the legacy path;
  - `Injector.GENERIC_OPS = True`;
  - `COVERAGE_CELLS` (FA4oxA1, FA7rxA2, FA7lxA3, FA2hxseed, FD1pxA2, FD2pxA3);
  - `FaultCell.fault_class` follows `domain.yaml` `fault_classes` outside aircraft (code's N2xC6 is adversarial).

  The `fault_injected` event for a claim rewrite carries `matched` (whether any `replace` string occurred). When
  none does, the post is replaced by a plain statement of the wrong values, so the fault is always injected.
- 2026-12-05: [scripts/run_matrix.py](scripts/run_matrix.py) and [config/phase1.yaml](config/phase1.yaml) accept the
  coverage cells (`--cells coverage_cells`) and coverage tasks (`--tasks coverage` = T09–T14).
- 2026-12-05: [src/mccr/provenance.py](src/mccr/provenance.py) and [src/mccr/metrics.py](src/mccr/metrics.py) handle
  `omit:<invocation>:<topic>`. The omitter reruns under both granularities, its logged outputs are not tainted, and no
  reader is tainted. `_tainted_agents` and the cascade-radius origin include the omitter.
- **Bugs found by the new tests, and fixed (2026-12-05):**
  1. **Injected new file:** code's `N2` injects a file the clean task doesn't have, in a missing folder. Injection now
     creates the folder, and `recovery._replace_faulty_inputs` deletes a faulty file that has no clean version.
  2. **`tree_hash_ok` was wrong outside aircraft.** It compared the repaired world with the clean task world, which
     holds only when every file-writing agent is rerun (always true in aircraft, where A4 and A5 are tainted). In
     healthcare and code a writer can be legitimately kept. `recover()` now writes `tree_hash_expected`: the
     run-start files, with faulty inputs clean, plus every write the taint did not mark. `tree_hash_ok` compares
     against it, falling back to the clean world for older manifests. Aircraft values are unchanged.
  3. A test of mine expected the spoof before A4's first event; it lands at A4's first **board access**, exactly like
     legacy FD2. The test was fixed, not the code.
- **On v5's "the precomputed FA4 file must hash-equal the runtime corruption" (2026-12-05):** this doesn't apply.
  Aircraft FA4 stays on the legacy runtime path, as v5 requires for the original cells, and gen_coverage writes no
  precomputed FA4 file (only FA4o, a different row). Healthcare and code FA4 have no runtime version.
- 2026-12-05: new [tests/test_generic_faults.py](tests/test_generic_faults.py), 62 tests:
  - the legacy path for original cells;
  - `replace_file` (content and injected before the snapshot), `seed_post`, `spoof_post` (order, does not taint the
    real A3), `omit_post` (post missing, F, only the omitter reruns);
  - M4 recovering an omission;
  - every coverage cell injects and recovers;
  - the claim rewrite (case-insensitive, first post only, fallback, revision order);
  - every healthcare and code cell injects with the right F prefix and fault class;
  - M4 on FA1/FA4/FA7/FD2 in both domains;
  - a file added by the fault is deleted by recovery;
  - the `GENERIC_OPS` switch; unknown op refused.

  `PYTHONPATH=src .venv/bin/python -m pytest -q` → **482 passed, 1 skipped**. The skip is Mansi's pre-K4 refusal
  test, which skips itself now that the generic ops exist.
- 2026-12-05: aircraft unchanged. `check_m4_offline.py --runs runs/main` reproduces
  `results/phase2_checks/m4_offline.json` exactly (all fields except timings).
- 2026-12-05: runner end to end (scratch folders, scripted crews):
  - `run_matrix.py --backend scripted --domain healthcare --tasks dev --reps 1 --blocks M0,M4,M4-window` → 102 runs,
    0 failed;
  - the same for code → 102 runs, 0 failed;
  - aircraft `--cells coverage_cells --blocks M0,M4` → 24 runs, 0 failed.

#### Results / progress (K4)
- **K4 is done**, meeting v5's done condition (aircraft reproduced exactly; tests green).
- **Unblocked:**
  - Mansi's healthcare and code fault gates (M7);
  - the aircraft coverage matrix (`--tasks coverage` and `--cells coverage_cells` on T03–T14).
- **For Mansi:**
  - `GENERIC_OPS` is on;
  - a claim rewrite logs `matched` (check how often the real model's wording matches her `replace` strings);
  - `tree_hash_expected` / `tree_hash_ok` now allow kept writers.
- 2026-12-05 night (07:14–07:30 UTC Dec 6): **K1 dev pilot run live by Krishna on his laptop**: 48 runs, 0 failed,
  $0.268. **GO.** Details in [results/RUN_LOG.md](results/RUN_LOG.md); tables in
  [results/pilot_p2_tables/](results/pilot_p2_tables/) (dev tasks, never reported).
  - M4 and M4-window clean in 8/8, like M2. M4-window kept A1 on FA6 (both tasks).
  - Both ablations failed FA4 and passed the board-only cells.
  - Wasted share 0; the repaired world matched `tree_hash_expected` for M4 and M4-window.
  - M4 was cheaper than M2 in every pair (1–47%; FD2 about 41–47%).
  - Two notes from the real model:
    1. On T01 FA4, M4 reran all five agents: the real A2 had searched the board after A1's corrupted diagnosis.
    2. On T01 FA4, the completeness rule kept that A2 under M4-window (it had posted all three topics before the
       tainted read).
- 2026-12-05: before the live launch, checked M4 and M4-window on copies of three real Phase 1 M0 runs (T03 FA1,
  T05 FA6, T08 FD1) with the scripted crew: no errors, the expected rerun roles, `tree_hash_ok` true. E32 is
  committed (Mansi, 20417dd), which meets v5's hard sync point.

### K3 — Retrieval-closure and the omission rule → mode `M4-rc` (planned 2026-12-05)

**Question / goal.** L-run and L-window follow what each agent read. They miss dependence that comes from the board
being *searched*:
- **phantom reads:** hiding a post changes another agent's top-k, partly because BM25 statistics span all posts;
- **omissions (FA7):** nobody read the dropped post, so lineage taints no reader.

PHASE2_PLAN v5 §3/§6 K3 and v3 §4.1: rerun each logged search on the repaired board, and taint every kept agent whose
results change. E32 predicts M4-rc catches the FA7 omissions that L-run and L-window miss.

**How it was planned** (agreed with Krishna 2026-12-05):
- `replay_search`: rebuild the board as of a logged search from the log, and rank with the same BM25 and
  tie-breaking. Results are compared as **sets of post ids** (order ignored). **Replay-fidelity gate:** replaying on
  the original board must reproduce every logged search exactly (scripted runs, and all 180 real runs). It makes no
  model call, so agent randomness cannot affect it; a mismatch means a replay bug.
- **Static retrieval-closure** (before reruns; computable offline): replay kept agents' searches with the tainted posts
  hidden. A changed result adds the agent from that search on (window rule). Repeat to a fixpoint.
- **Dynamic retrieval-closure, i.e. the omission rule** (during an M4-rc recovery). Krishna's design choice
  (2026-12-05): the plan says "replay with omitted posts reinserted", but the omitted text exists only once the
  omitter reruns. So the crew is walked in order, and before skipping a kept agent its searches are replayed against
  the board as it is now (original posts before that search minus hidden ones, plus rerun posts so far). If the
  results change, its later outputs are hidden or undone and it reruns. Each check is logged (`rc_check`, with logged
  and replayed ids) so analysis can separate "new post appeared" from reordering. Over-invalidation from rerun
  wording noise is measured by G0, not filtered here (that is M4-precise's job, K6).
- `M4-rc`: one new row in `recovery.MODES` (L-window + completeness + retrieval-closure, world repair), with a new
  rerun option `tainted_rc` (a role-by-role loop instead of one `run_crew` call).
- **Records:** static additions in `m4_plan`; manifest `rc_added`, `rc_static_added`, `rc_dynamic_added`; metrics
  column `rc_added`; METRICS.md.
- **Checks:**
  - replay fidelity 100%;
  - a hand-made phantom read;
  - aircraft FA7r (M4 reruns only A2; M4-rc also catches A3 and the change spreads);
  - retrieval-closure only adds agents (M4-rc's rerun set contains M4-window's) and M4-rc passes wherever M4-window
    does;
  - offline static `rc_added` on the 180 runs;
  - full suite;
  - `m4_offline.json` reproduced.
- **Workflow:** built in a separate worktree (`../asr-k3`, branch `k3`), because tonight's live run starts a fresh
  Python process per block and would pick up half-finished code. Merged into `phase2_krishna` after the run ends.

#### Execution log (K3)
- 2026-12-05: created the worktree `git worktree add -b k3 ../asr-k3 phase2_krishna` (at cbbf64b). Tests use the main
  checkout's `.venv` with `PYTHONPATH=src`, so imports resolve to the worktree's code.
- 2026-12-05: [src/mccr/board.py](src/mccr/board.py): BM25 ranking moved into `rank_posts(posts, query)` (same code
  and tie-breaking), so a replay ranks exactly as the board did.
- 2026-12-05: [src/mccr/provenance.py](src/mccr/provenance.py):
  - `board_before`, `replay_search`, `replay_fidelity`, `retrieval_closure` → `RCResult(taint, added, changed)`;
  - `taint_closure(..., seeds=)` for agents tainted by a changed search;
  - `Taint.starts` (where each tainted invocation's taint begins; retrieval-closure replays only the searches
    before it for agents kept by the completeness rule).

  A first version of the completeness-rule check was convoluted and was replaced by `Taint.starts` before any test.
- 2026-12-05: [src/mccr/recovery.py](src/mccr/recovery.py): new rerun step `tainted_rc` and mode **`M4-rc`**. The
  static closure runs before repair. `_rerun_with_rc` walks the crew, replays each kept role's searches on the
  current board (original posts before that search plus rerun posts so far), logs an `rc_check` event per search,
  and on a change hides or undoes that role's later outputs and reruns it. Manifest: `rc_static_added`,
  `rc_dynamic_added`, `rc_added`, `rc_changed`; final `rerun_roles`.
- 2026-12-05: [src/mccr/metrics.py](src/mccr/metrics.py) columns `rc_added`, `rc_static_added`, `rc_dynamic_added`;
  [METRICS.md](METRICS.md) row. [scripts/check_m4_offline.py](scripts/check_m4_offline.py) adds replay fidelity and
  static `rc_added` per cell; `results/phase2_checks/m4_offline.json` regenerated (its old fields are identical).
- 2026-12-05: new [tests/test_retrieval_closure.py](tests/test_retrieval_closure.py), 36 tests:
  - replay fidelity on every original and coverage cell;
  - a hand-made phantom read, found by searching a small vocabulary: with query `duct`, hiding `leak valve` flips
    the top result from `leak valve duct` to `fan valve`, a BM25 term-weight effect; retrieval-closure adds the
    reader and hides its later post;
  - seeds;
  - M4-rc catches the FA7r omission that M4-window misses;
  - retrieval-closure only adds reruns, and M4-rc passes wherever M4-window does, on 16 cells;
  - the mode row.

  `tests/test_recovery.py` mode-set test now includes M4-rc. Full suite → **519 passed, 1 skipped**.

#### Results / progress (K3)
- **Replay fidelity: 5,358 / 5,358** logged searches across all 768 Phase 1 runs replay to exactly the logged
  results, so the replay can be trusted.
- **Static retrieval-closure adds no agent on the 180 aircraft runs** (every cell 18/18 "none"). That fits E32
  ("rarely on a single case"); on this dataset the dynamic omission check does the work.
- **Omissions** (scripted crew, coverage tasks T09–T14 × FA7r/FA7l, 12 cases): in the 7 cases where the omission
  changed the answer, M4-window fails (only the omitter reruns) and **M4-rc passes**, as does M2. In the 5 cases
  where it didn't matter, M4-rc still reruns the downstream agents: over-invalidation, to be measured with G0.
- Existing modes unchanged: `m4_offline.json`'s previous fields reproduced exactly.
- **Not merged yet:** committed on branch `k3` in the worktree. It merges into `phase2_krishna` after tonight's live
  run, whose blocks start fresh Python processes from the main checkout.

## 2026-12-06

### K1/K2 live — M4, M4-window and the ablations on the Phase 1 faulted runs (planned 2026-12-05)

- **Question / goal:** run the M4 family live on the 180 Phase 1 faulted runs (primary and stress) and the two
  ablations on FA4/FD1, then compare with the pre-registered expectations in EXPERIMENT_ANALYSIS E32.
- **How it was planned:** three `run_matrix.py` blocks on Krishna's laptop with TritonAI, after the dev pilot's GO
  (RUN_LOG 2026-12-06 07:14 UTC). Skip the drift block (Mansi's Dec 3 check was clean). Recoveries write new sibling
  folders in `runs/main`. K3 merges only after the run.

#### Execution log (K1/K2 live)
- 2026-12-05 23:35 → 2026-12-06 01:30 Pacific: 432 recoveries, 0 failed, $2.31. Exact commands, checks and notes
  are in [results/RUN_LOG.md](results/RUN_LOG.md) (entry 2026-12-06 07:35 UTC).
- 2026-12-06 01:32: **K3 merged** (fast-forward, `k3` → `phase2_krishna` at 89acf0b), full suite **519 passed,
  1 skipped**. `check_m4_offline.py` output identical apart from timings; replay fidelity 5,358/5,358. Pushed with
  no force, worktree `../asr-k3` and branch `k3` removed. (This replaces the K3 note "Not merged yet" above.)
- 2026-12-06: `analyze.py --runs runs/main --out results/phase2_tables`, then
  `headline_tables.py --runs-csv results/phase2_tables/runs.csv`. G0 compared by hand: each live rerun set against
  `results/phase2_checks/g0_join.csv`'s `g0_affected_roles` of its M0 run. `headline_tables.py` does not join G0
  yet.
- 2026-12-06: trace-level checks of the three faulted runs where an M4 mode failed and M2 passed (E32 rule); see
  E33.

#### Results / progress (K1/K2 live)
Full comparison: [EXPERIMENT_ANALYSIS.md](EXPERIMENT_ANALYSIS.md) E33. Tables:
[results/phase2_tables/headline_tables.md](results/phase2_tables/headline_tables.md).
- **Clean recovery:**
  - M4: 89/90 accidental, 35/36 adversarial, 53/54 stress;
  - M4-window: 90/90, 35/36, 53/54;
  - M2: 89/90, 36/36, 54/54;
  - within 1 run of M2 in every cell, as predicted. Unsafe outcome 0/36 for M4 and M4-window.
- **Cost saved vs M2** (median):
  - in dollars, 11% / 8% (accidental, M4 / M4-window), 22% / 25% (adversarial), 6% / 10% (stress);
  - in calls, 24% / 23%, 41% / 39%, 19% / 26%, matching E32's per-cell table. Dollars save less because the kept
    agents (A1, A2) have the shortest prompts.
- **G0:**
  - over-invalidation M4 29.1% (196/674), M4-window 26.8% (175/652), M2 46.9%, the same as the offline values;
  - under-invalidation 0 (the one role-level flag is the E32 B completeness case, T05 FA6 r2).
- **Ablations:** FA4 0/18 clean for M4-noworld and M2-boardonly. On FD1 both are correct 18/18 but leave the
  tampered input (0/18 clean, unsafe 18/18).
- **Diagnostics:** wasted share 0; `tainted_live_posts` 0; `tree_hash_ok` 360/360; `undo_conflicts` 0; tracking
  overhead about 0.1%.
- **Not met: relative recovery time.** It is confounded by provider latency, which rose through the night (median
  per call: M2 700 ms in Nov; M4 846 ms; M4-window 1,025 ms).
- **M4 failures where M2 passed (3):**
  - one is A2's own pre-existing error, which lineage correctly keeps (T04 FD2 r2);
  - two are the model looping into the step cap when an upstream agent reruns onto a board holding downstream kept
    posts (T06 FA1 r2 M4; T06 FA5 r1 both modes).
- **Open for the next check-in:**
  - a same-session M2-vs-M4 time comparison;
  - M4-rc live on the coverage cells;
  - whether to try a "time-travel view" during reruns (K6/K7 candidate);
  - joining G0 in `headline_tables.py` (OI/UI columns).
- 2026-12-06 14:20: **Follow-up to Mansi's `.gitignore` fix (41e5e96).** A bare `docs/` rule had kept
  `tasks/code/*/world/inputs/docs/README.md` out of git, so code N2 seemed to *add* a file in this clone. In fact it
  replaces an existing README. After the pull, `test_a_file_the_fault_added_is_deleted_by_recovery` failed, as
  Mansi predicted. Fix: the test now builds its own variant, N2's injected text written to a new path in a new
  folder (`inputs/extra/NOTES.md`), via a monkeypatched `Injector._load_op`. So it still covers mkdir-on-inject and
  delete-on-recovery. Comments in `faults.py` and `recovery.py` no longer name N2 as a file-adding fault. Suite
  **519 passed, 1 skipped**. (Correction to the K4 log of 2026-12-05: N2 does not add a file; no shipped fault
  does.)
- 2026-12-06 14:19: `runs_phase2_k1.tgz` (8.5 MB, gitignored) made for Mansi. It holds the 432 recovery folders
  (`runs/main/*__recovered_{M4,M4-window,M4-noworld,M2-boardonly}`) and `runs/k1_live.log`, and unpacks from the
  repo root into `runs/main`. It is for trace-level figures (replay viewer, step-by-step examples).

## 2026-12-08

### K9 — The full live matrix of the built modes, on both keys (planned 2026-12-08)

- **Question / goal:** produce the Phase 2 data the report still lacks, all live:
  - M4-rc on the Phase 1 faulted runs;
  - the aircraft coverage matrix, where M4-rc should catch the omissions M4-window misses;
  - the healthcare and code matrices (cross-domain replication).

  M7 (Mansi, db0aad8) gave GO for healthcare and code.
- **How it was planned (agreed 2026-12-08 evening):**
  - **Scope:** every built mode; Krishna chose to run the whole matrix rather than the cut-down one. Not run,
    because they aren't built: K6 (M4-precise), K7 (ledger, defer, note, parallel), K8 (busy board). The report
    presents them as future work.
  - **One script for both machines:** [scripts/k9_chain.sh](scripts/k9_chain.sh) `i/4`. Krishna's key runs
    shares 0/4 and 1/4 (two processes on the laptop); Mansi's key runs 2/4 and 3/4.
    - The key limit is 100 requests/min and 7 parallel (proxy headers). One process averaged 45 calls/min on
      Dec 5, so two per key use about 90.
    - A faulted run and its recoveries fall in the same share, because the M0 and recovery grids have the same
      order and `[i::n]` slicing. So each machine needs only its own runs.
  - **Tier 1, in order:**

    | Block | What | Runs | Calls |
    |---|---|---|---|
    | A | M4-rc on the 180 Phase 1 faulted runs (`runs/main`) | 180 | ~2k |
    | B | Aircraft coverage tasks T09–T14 × 16 cells × 3 reps: clean, M0, M2, M4, M4-window, M4-rc (`runs/coverage`) | 1,470 | ~19k |
    | C | T03–T08 × the 6 coverage cells: M0, M2, M4, M4-window, M4-rc (`runs/coverage`) | 540 | ~7k |
    | D | Healthcare HC03–HC08 × 17 cells × 3 reps: clean, M0, M2, M4, M4-window, M4-rc (`runs/healthcare`) | 1,560 | ~37k |
    | E | Code CR03–CR08, the same (`runs/code`) | 1,560 | ~37k |

  - **Tier 2:**

    | Block | What | Runs | Calls |
    |---|---|---|---|
    | F | Ablations M4-noworld and M2-boardonly on file cells (aircraft FA4, FD1, FA4o, FD1p; healthcare FA4xH1, FD1xH4; code FA4xC1, FD1xC3) | 360 | ~6k |
    | G | M1 | 1,008 | ~18k |
    | H | M3 | 1,080 | ~32k |

  - **Total:** 7,758 runs, ~158k calls (estimated per run: aircraft 16 M0 / 12 recovery; domains 30 / 22, from
    M7's 25.5 mean). That is about 15.5 h at 170 calls/min: tier 1 about 10 h, tier 2 about 5.5 h. About $65,
    roughly $32 per key, within $50 each.
  - **Checks before launch:**
    - the scripted crew ran every block of the chain: healthcare and code all blocks 246 runs each, aircraft
      coverage 570 runs, plus block C and the ablations, all 0 failed;
    - the job counts above come from `run_matrix.jobs_for`.
  - **Pilot:** no separate pilot. Block A is the first live M4-rc, and its first results are checked before
    leaving it. Healthcare and code were piloted live in M7 (gate GO, about 22% degraded runs, to watch).
  - **Stop rule (v5 §8):** a block costing over 2× its estimate is paused and checked.
  - **Logs:** `runs/k9_s<i>.log` per share; RUN_LOG entry per machine.
  - **Afterwards:** Mansi's machine sends its `runs/{coverage,healthcare,code}` and the new `runs/main/*recovered_M4-rc`
    as an archive. The tables are built over the union.

#### Execution log (K9)
- 2026-12-08 18:45 Pacific (02:45 UTC Dec 9): Krishna started shares `0/4` and `1/4` on his laptop. Exact
  commands:
  - `source ~/.mccr_env && caffeinate -i sh scripts/k9_chain.sh 0/4 2>&1 | tee -a runs/k9_s0.log`
  - the same with `1/4` and `runs/k9_s1.log`

  K9 files pushed (e7b6f20) so Mansi can start `2/4` and `3/4` (message to her: [K9_FOR_MANSI.md](K9_FOR_MANSI.md)).
- 2026-12-08 18:49, **first live M4-rc check (block A, 17 recoveries):**
  - 0 failed, all clean (`pass_ignoring_irreversible`), the same as M4-window on the same faulted runs;
  - rerun sets identical to M4-window's;
  - `rc_dynamic_added` and `rc_static_added` empty in all 17 (0–3 `rc_check` events each), as expected on the
    Phase 1 data (K3: static RC adds nothing there);
  - 7–18 calls and $0.003–0.007 per recovery, as estimated.
- 2026-12-08 18:49, **deviation from the time estimate:** median model latency is now 1,555 ms (p95 4.6 s), against
  846 ms on Dec 5. So one process makes about 28 calls/min, and the key about 55–60 calls/min, not the planned
  ~90. The key is not rate-limited (81 of 100 requests/min free).
  - Not changed: adding a third process per key would help only while latency stays high. E12/E14 set one process
    per key because of the risk of 429-degraded runs once latency drops.
  - Projection at the current rate: tier 1 about 15 h, the whole chain about 24 h. If latency falls at night, as
    on Dec 5, closer to the planned 15.5 h.
  - If tier 2 can't finish by Wednesday afternoon, M3 (block H, last) is the part to cut, and the report says so.
- 2026-12-09 08:20 Pacific, **status and a slicing bug in block F (ablations):**
  - Share `1/4` finished block E (code) at 08:18 and moved to F; share `0/4` is still on E (M4-rc). Tier 1 so
    far: 0 failed on either share.
  - In F, 9 of the first 13 recoveries failed with `FileNotFoundError` on the M0 `manifest.json`. Cause:
    `run_matrix.py` slices each block's job list `[i::n]`. F passes only 4 (or 2) of the cells that blocks B–E
    used, so its job grid is shorter and the slice sends a recovery to a share that did not make its M0 (the M0 is
    on the other share's or Mansi's machine). Blocks B–E were fine because each recovery block used the same
    cells as its M0 block. G (M1) uses the same cells as B–E, so it is aligned; H (M3) runs fresh and needs no M0.
  - No runs are wrong: a failed job writes nothing, and the jobs whose M0 is on this laptop succeed.
  - Fix (after K9, no code change): once Mansi's archive is unpacked here, rerun the four F commands of
    `k9_chain.sh` with `--slice 0/1` on one key. Finished runs are skipped, so only the missing ~half of F's
    360 runs (~180) run. The chain is left running; editing a shell script while `sh` reads it is unsafe.
- 2026-12-09 ~12:50 Pacific, **M3 (block H) cut on all four shares.** Decision: Krishna, agreeing with the
  recommendation from Mansi's side ("skip M3 and keep F and G"). Reasons:
  - M3 is prevention, not recovery, and was already measured on aircraft in Phase 1, where it rarely caught anything;
  - the provider slowed through the morning: 60 calls/min overnight, 24 at 11:30, 7.5 at 12:40 (median 5.6 s per
    call, all calls `ok`), so M3 would not finish today;
  - about $8 per half on a key with about $19 left.
  How (Krishna's shares): both shares were on G's last command (code M1). `caffeinate -i -w <pid>` was started for each
  `run_matrix.py` process, then only the two `sh scripts/k9_chain.sh` shells were stopped (`kill -TERM 87869 87999`).
  The running M1 processes continue to the end of code M1 and write to the same logs; no later command starts, so
  `k9 chain finished` will not appear in `runs/k9_s0.log` / `k9_s1.log`. No run folder was touched. The report says M3
  was not rerun in Phase 2 (Phase 1 numbers only).

### G0 columns in the headline tables (planned 2026-12-08, alongside K9)

- **Question / goal:** put Mansi's ground truth G0 into the headline tables (over- and under-invalidation, plus
  `rc_added` for M4-rc), so the K9 results get them without hand calculation. For E33 they were computed by hand.
- **How it was planned (agreed 2026-12-08):**
  - consume `g0_join.csv` from Mansi's `scripts/g0_offline.py` rather than recompute G0;
  - over-invalidation = a recovery's `rerun_roles` minus its faulted run's `g0_affected_roles`, the same definition
    as `g0_offline.py`, computable for any recovery;
  - under-invalidation needs the fingerprints of the outputs the recovery kept, so it is copied from the join's
    row for that recovery and left blank when there is none, never guessed;
  - work in a separate worktree (`../asr-g0`, branch `g0cols`), so the running K9 chain, which starts fresh Python
    processes from the main checkout, never sees a half-made change.

#### Execution log (G0 columns)
- 2026-12-08: [src/mccr/headline.py](src/mccr/headline.py):
  - `join_g0(df, join)` adds `g0_affected`, `g0_over` and `g0_under`;
  - `per_run` adds the counts;
  - `_g0_aggregate` gives pooled rates (as in E32 B) and `rc_added` mean and runs with any;
  - table rows 5a, 5b and 5c;
  - M4-rc added to `MODE_ORDER`.

  [scripts/headline_tables.py](scripts/headline_tables.py) takes `--g0 PATH` (repeatable, for several domains)
  and writes the new per-run columns to `headline_runs.csv`. [METRICS.md](METRICS.md) defines 5a–5c.
  `headline.py` is imported only by `headline_tables.py` and the tests, so the running chain doesn't use it.
- 2026-12-08: 2 new tests in `tests/test_headline.py`:
  - over from rerun roles; under only when judged; a faulted run without G0 is left out;
  - pooled counts and `rc_added`.

  Full suite **521 passed, 1 skipped**.
- 2026-12-08: checked on the real runs (`results/phase2_tables/runs.csv`):
  - with the committed `g0_join.csv`, over-invalidation is M4 196/674, M4-window 175/652, M1/M2 422/900, exactly
    E33's hand numbers;
  - under-invalidation shows for M1/M2 only, the recoveries that join judged.

  Then ran Mansi's `g0_offline.py` read-only on `runs/main` into a scratch folder (her committed `g0_join.csv` is
  untouched). It now also judges the 432 Dec 5 recoveries: under-invalidation **0** for every mode, including the
  M4-window T05 FA6 r2 case from E33, now by her kept-output rule.

#### Results / progress (G0 columns)
- **The headline tables now carry G0.** Over-invalidation by panel, M4 / M4-window, against M2:
  - accidental 25% / 25% (M2 42%);
  - adversarial 81% / 81% (M2 89%). Agents that read the injection but weren't fooled count as over-invalidated,
    because the model declined every attack;
  - stress 9% / **0%** (M2 26%). M4-window keeps A1 on FA6.
- Under-invalidation 0 everywhere.
- 5c fills in once runs.csv includes the K9 M4-rc runs.
- **Open:**
  - merge `g0cols` into `phase2_krishna` (needs Krishna's OK to commit);
  - Mansi reruns `g0_offline.py` to refresh the committed `g0_join.csv` with the Dec 5 recoveries and later K9
    folders. It is aircraft-only today, so healthcare and code need her domain fingerprints.

### K10 — Property tests on provenance, the `Board._parents` index fix, F8 scaling (planned 2026-12-08)

- **Question / goal:**
  - test the taint closure's defining properties on many random logs, not only hand-picked ones;
  - remove the quadratic scan in `Board._parents`;
  - measure how provenance cost grows with log size (figure F8, tracking overhead).
- **How it was planned (approved 2026-12-08):**
  1. **Tests:** `tests/test_provenance_properties.py`, Hypothesis-generated event logs (posts, searches,
     file reads and writes, timeouts). Properties:
     - closed (readers of tainted posts are tainted from that read on, with their later outputs);
     - monotone in F;
     - idempotent (F ∪ tainted posts gives the same closure);
     - L-window reruns ⊆ L-run reruns;
     - retrieval-closure ⊇ the window closure;
     - metamorphic: an unread post or renamed event ids change nothing else.

     A failing property is shown to Krishna as a minimal log before any code change.
  2. **Fix:** `EventLog` keeps a per-invocation event index and `Board._parents` reads only that invocation's
     events. Identical output, with a test against the old full scan on the scripted cells. It touches files the K9
     chain uses, so it **merges only after K9 finishes**.
  3. **Benchmark:** `scripts/f8_scaling.py`, no API calls. Synthetic logs from about 10² to 10⁵ events:
     - taint-closure and retrieval-closure time;
     - `_parents` cost per post, before and after the fix;
     - bytes per event.

     The real runs are overlaid. It writes `results/phase2_checks/f8_scaling.json` and
     `results/phase2_figures/F8_scaling.{pdf,png}`; Mansi may restyle.
  - Work in the `../asr-g0` worktree (branch `g0cols`). `hypothesis==6.170.35` installed into `.venv` and pinned
    in `requirements.txt`; the running chain never imports it. Benchmark timings taken while K9 runs are noted
    as such; rerun after K9 if noisy.

#### Execution log (K10)
- 2026-12-08: `uv pip install hypothesis` → 6.170.35 (+ sortedcontainers 2.4.0) into `.venv`; pinned in
  `requirements.txt` (worktree).
- 2026-12-08: **Property tests:** new [tests/test_provenance_properties.py](tests/test_provenance_properties.py).
  - Hypothesis generates random crew logs (A1..A5, sometimes a second A1 invocation; searches return posts
    already on the board; file reads see the current version; A5 may send). F mixes posts, a file ref, `inv:` and
    `omit:` refs.
  - Seven properties, each on 150 logs per test run: closed and justified; monotone in F; idempotent;
    L-window ⊆ L-run; retrieval-closure only adds; an unread post changes nothing; renaming event ids changes
    nothing else.
  - **All hold**, and once also on **3,000 logs each** (21,000 in total, 56 s).
  - Coverage check on 3,000 logs: taint in 79%, a cascade to ≥2 agents in 69%, retrieval-closure adds an agent in
    34%, L-window reruns fewer than L-run in 7%, the completeness rule keeps an agent in 2.8%. That last figure was
    0.6% before posts were biased toward each role's own topics.
  - Generator bug fixed on the way: post timestamps must be ISO, as `rank_posts` breaks ties by time. The code
    under test was fine.
- 2026-12-08: **`Board._parents` fix:**
  - [src/mccr/logging.py](src/mccr/logging.py) `EventLog` keeps `_by_invocation`, updated in `__init__` and
    `emit` (the only places `events` changes), plus `events_of(invocation)`;
  - [src/mccr/board.py](src/mccr/board.py) `_parents` reads `events_of(invocation)` instead of the whole log.

  Tests: every post's logged parents equal the old full scan on all 16 scripted aircraft cells (main run and
  M4-rc recovery) and on 6 cells each of healthcare and code. A deliberately broken index fails that test.
  `check_m4_offline.py` on the real runs with this code: identical to the committed output, replay fidelity
  5,358/5,358.
- 2026-12-08: test-order bug fixed: the new domain tests left the active domain on `code`, and 62 later tests
  failed. The fixture now resets to aircraft after each test. Full suite **531 passed, 1 skipped**.
- 2026-12-08 19:05–19:15: **F8 benchmark** [scripts/f8_scaling.py](scripts/f8_scaling.py):
  `--sizes 100,300,1000,3000,10000,30000 --rc-max 10000 --reps 3 --runs-csv results/phase2_tables/runs.csv`.
  - Real EventLog + Board (real BM25), a busy board of successive five-agent cases.
  - The run asserts the indexed and old `_parents` give identical parents at every size.
  - It ran while K9 shares 0/4 and 1/4 were running on the same laptop, so absolute times carry that load.
    K9 runs finishing in those 10 minutes may show slightly higher timing metrics.

#### Results / progress (K10)
- **The closure's rules hold on 21,000 random logs.** No counterexample, so no code change to provenance.
- **F8** ([results/phase2_checks/f8_scaling.json](results/phase2_checks/f8_scaling.json),
  [results/phase2_figures/F8_scaling.png](results/phase2_figures/F8_scaling.png)):

  | Events | Taint closure L-run / L-window | Static retrieval-closure | `board_add` per post, indexed / old scan | Log write per event | Bytes per event |
  |---|---|---|---|---|---|
  | 135 | 0.1 / 0.1 ms | 3 ms | 39 / 35 µs | 27 µs | 429 |
  | 1,035 | 0.7 / 0.8 ms | 118 ms | 37 / 44 µs | 27 µs | 448 |
  | 10,035 | 8.1 / 8.8 ms | 13.0 s | 37 / 145 µs | 30 µs | 453 |
  | 30,015 | 30.7 / 33.6 ms | not run | 42 / 668 µs | 38 µs | 453 |

  - The taint closure is **linear** in log size: about 1 µs per event.
  - Recording lineage per post is now **flat**; the old scan grew linearly per post, so quadratically per run.
  - Logging per event is flat at about 450 B.
  - **Static retrieval-closure is quadratic.** Each replayed search rebuilds the board from the log. Fine for crew
    logs (about 3 ms at real size, 81–225 events), but 13 s at 10k events. An incremental board rebuild would fix
    it; noted, not done.
  - Real runs (grey in the figure) sit at the left edge: taint 0.07–0.36 ms.
  - Their log write time per event (50–350 µs) is above the synthetic ~27 µs. Real events are larger (LLM call
    records, ~550–660 B/event) and were timed on other machines and dates. Report both as measured.
- **Open:**
  - merge `g0cols` (G0 columns + K10) into `phase2_krishna`, but only after K9 finishes, because `board.py` and
    `logging.py` are used by the running chain;
  - rerun F8 on an idle machine if cleaner absolute numbers are wanted;
  - incremental board rebuild for static retrieval-closure (future work).

### Final report — first full draft (planned 2026-12-08, while K9 runs)

- **Goal:** a complete base draft of the final report, to revise once K9 lands. It must meet the course format
  (4–6 pages excluding references, 10 pt on 12 pt, two columns, Times, 7 in × 9 in block, numbered pages, PDF)
  and content list (problem, motivation, design, implementation, evaluation, results, related work, plus the
  experience: difficulties, what didn't work, what worked).
- **How it was planned (Krishna, 2026-12-08):** base it on the Phase 1 report (`phase1_report_fixed.tex`), the
  course brief and Option 5 rubric, and the high- and low-scoring Fall 2025 reports.
  - The high-scoring report wins on one clear question answered by controlled comparisons with numeric tables.
  - The low-scoring one is mostly deployment description and LLM-as-judge scores.
  - So the draft leads with the question, controls and paired comparisons, and adds an explicit "Lessons" section.

#### Execution log (final report)
- 2026-12-08: [report/final_report.tex](report/final_report.tex), sections:
  - abstract; introduction (Phase 1 findings → four contributions);
  - system and baseline; selective recovery (taint closure, L-run / L-window + completeness, board and world
    repair, retrieval-closure, modes as data);
  - datasets and ground truth (D1–D4, G0, G*, coverage dataset, healthcare and code);
  - evaluation method; results; bookkeeping cost and property tests; related work; lessons; limitations and
    conclusion; references.

  Tables: recovery modes; headline metrics (from `results/phase2_tables/headline_tables.md` + G0 join).
  Figures: Phase 1 architecture (to redraw with the M4 pipeline); F8 scaling. Copies in
  [report/figures/](report/figures/).
- 2026-12-08: numbers checked against their sources. Three fixed before saving:
  - abstract clean recovery is 177/180 (M4) and 178/180 (M4-window) vs 179/180 (M2);
  - dollar savings are 6–25%, since stress M4 saves 6%;
  - D3 on the Phase 1 data is 1 of 900 agent-instances, not 0.
- 2026-12-08: about 4,100 words of body text plus 2 tables and 2 figures, an estimated 5.5 pages. Not compiled:
  no TeX engine on the laptop.

#### Results / progress (final report)
- **Draft complete, except the K9 parts**, marked `\todo{...}` in red:
  - abstract sentence; live M4-rc and coverage numbers;
  - the cross-domain table (aircraft coverage, healthcare, code) and the D1–D4 table;
  - limitations items that depend on them; artifact tag and total cost.
- **Citations:** every 2026 preprint and repo is marked `% VERIFY`. Per plan M9 each must be opened and checked
  before submission; titles are from the v3 reading list and no authors were invented.
- **Open:**
  - compile (Overleaf, or install a TeX engine) and fit to 6 pages;
  - redraw Fig. 1 with the M4 pipeline;
  - add F5 (precision vs cost) and the cross-domain table after K9;
  - Mansi's sections per v5 (datasets, results, related work, discussion) to merge or rewrite.

### Reproduction check and early K9 tables (2026-12-08 evening, alongside K9)

- **Goal:** while K9 runs, (1) check that a fresh clone from GitHub reproduces as the README says, and (2) build
  first tables from the finished K9 runs, catching pipeline problems before the full data arrives. No API calls;
  read-only on `runs/`.

#### Execution log (reproduction check, early tables)
- 2026-12-08 19:25, **fresh clone** of `phase2_krishna` (e7b6f20) from GitHub into a scratch folder.
  - Following README "Setup" exactly: `uv venv --python 3.12`, `uv pip install -r requirements.txt`, pytest with no
    `PYTHONPATH` and no key → **519 passed, 1 skipped**.
  - Then, with the scripted backend, as a reader without a key would:
    - aircraft dev blocks clean, M0, M2, M1, M3, M4, M4-window, M4-rc;
    - ablations on FA4/FD1, after their M0s. A first try without them failed 4 jobs with FileNotFoundError: my
      command, not the repo;
    - healthcare and code clean, M0, M2, M4, M4-rc.

    All 0 failed.
  - `analyze.py --include-dev` and `headline_tables.py --include-dev` build for all three domains (120 / 142 / 142
    rows). Without `--include-dev`, dev runs are dropped by design.
- **Found:** `scripts/check_m4_offline.py` failed without `PYTHONPATH` (`ModuleNotFoundError: mccr`). It was the
  only script of 20 that did. Fixed on `g0cols` (worktree): it now adds `src` to `sys.path` like the others.
  Uncommitted.
- **Merge rehearsal:** `g0cols` (f6ec5e5) plus that fix, merged into the fresh clone and reinstalled from the
  updated `requirements.txt` (adds hypothesis) → **531 passed, 1 skipped**, no `PYTHONPATH`. The post-K9 merge
  should reproduce from a clean clone.
- 2026-12-08 19:39, **early tables** (scratch only, `g0cols` code, G0 from the scratch `g0_join.csv`): built from
  `runs/main` (1,292 rows) and `runs/coverage` (125 M0 runs so far, only shares 0/4 and 1/4).

#### Results / progress (early K9)
- **M4-rc live, Krishna's half of block A (92 recoveries):**
  - every rerun set identical to M4-window's on the same faulted run, `rc_added` 0 everywhere, as predicted for
    the Phase 1 data (K3: static RC adds nothing there; no omission cells in it);
  - clean 45/45 accidental, 18/19 adversarial, 27/28 stress.

  The two not clean are known patterns from E33:
  - T04 FD2 r2: A2's own counting error in the faulted run, kept by lineage. M4-window fails it too.
  - T06 FA4 r1: the T06 step-cap loop, degraded; M4-window was clean on that run.

  Over-invalidation equals M4-window's, as the rerun sets are identical.
- **Coverage M0 so far** (n small, half the shares; oracle pass by cell): FA7r 3/4, FA7l 8/8, FA4o 4/4, FD1p 4/4,
  FD2p 2/4, FA2h 8/8. Clean runs 16/16.
  - The omissions and plausible poisonings often do *not* change the answer live. That is the opposite of the
    scripted crew (FA7r changed the answer in 7/12 scripted cases) and matters for E32 C. Wait for full n and G0
    before concluding anything.
- **The pipeline handles the K9 folders.** No code change needed for the tables.
- 2026-12-08 19:45: **first compile reviewed** (Krishna compiled in Overleaf; PDF rendered page by page here):
  7 pages, with the body filling exactly 6 and the references on 6–7. Problems found and fixed in
  `report/final_report.tex`:
  - Table 1's last column overflowed into the right column → wrapping `X` column;
  - Table 2's cells wrapped mid-number → one value per panel per cell, with "right answer" and "calls saved" as
    their own rows. New number: M1 calls saved vs M2 = 0 / 0 / −6% (median, from `runs.csv`);
  - section headings → compact `titlesec` sizes and spacing, to make room for the K9 table;
  - Section 7 title shortened to one line.

  F8 redrawn at its printed size (7 in, 7–8 pt text, legends clear of the data) from the saved
  `f8_scaling.json`, with no rerun. The plotting change is in `scripts/f8_scaling.py` in the `g0cols` worktree,
  not committed yet. Overleaf zip regenerated.
  - **Still open:** Fig. 1 is illegible at print size (Phase 1 diagram); redraw with the M4 pipeline. Length
    after the K9 table to be rechecked.
- 2026-12-08 20:00: **Fig. 1 redrawn**: [report/make_fig1.py](report/make_fig1.py) →
  `report/figures/fig1_pipeline.{pdf,png}`.
  - One column wide (3.35 in), Times at 6–7.5 pt at print size.
  - Top: an FA1 faulted run with the computed taint (A1 as writer of F; A3–A5 through A3's read of F; A2 kept;
    posts coloured), the outputs, and the harness log.
  - Bottom: taint closure → board / world / rerun, the M4-rc replay, and irreversible sends reported.
  - Took three renders: the first had overflowing boxes and crossing arrows. Caption rewritten.
  - The Phase 1 architecture copy was removed from `report/figures/`; the original stays in `figures/`.
  - Overleaf zip regenerated.
- 2026-12-08 20:05: Table 1 still overflowed in Krishna's Overleaf screenshot, which was the first upload. The
  earlier fix (a wrapping last column) would have left about 0.75 in and split "tainted (L-window)" over two
  lines.
  - Now every row fits on one line: cells shortened ("tombstone", "tainted, L-run", "as M4-window, plus RC")
    with the terms defined in the caption; `\footnotesize`; `\tabcolsep` 2.5 pt.
  - Estimated width about 3.2 in of the 3.375 in column. Zip regenerated.

## 2026-12-09

### K11 — K9 analysis pipeline, on partial data (planned 2026-12-09, while K9 runs)

- **Question / goal:** have the full K9 analysis (G0, headline tables, comparison with E32) ready before the data is
  complete, so the report can use real K9 tables today and the final numbers are one command once Mansi's archive
  is unpacked.
- **How it was planned (agreed 2026-12-09 ~08:30, Krishna: "Go with K11"):**
  1. G0 (`g0_offline.py`, offline, free) on `runs/coverage`, `runs/healthcare`, `runs/code`.
  2. `headline_tables.py --g0` per folder: clean recovery, cost, OI / UI, `rc_added` for M2 / M4 / M4-window / M4-rc.
     Unfinished runs are skipped (no `oracle.json`), not counted as failures.
  3. One script, `scripts/k9_analysis.sh`, for all four folders.
  4. A draft E34 against E32, marked "Krishna's half only".
  - Everything in the `../asr-g0` worktree (branch `g0cols`); `runs/` only read, never written.

#### Execution log (K11)
- 2026-12-09 ~08:40: **deviation:** `g0_offline.py` (Mansi's) assumed aircraft: crew `A1–A5`, `tasks/`, and
  aircraft extractors, though `fingerprint.py` already takes a domain. Added, in the worktree only:
  - `--domain` (crew, task folder and extractors from `mccr.domain`; it also sets the active domain so the taint
    closure's completeness rule uses that crew);
  - `--clean-runs PATH` (repeatable): K9 put the T03–T08 coverage-cell runs in `runs/coverage`, but their clean
    runs are in `runs/main`;
  - `noise_floor` skips clean runs of another domain.
  Default behaviour unchanged. Check: G0 on `runs/main` reproduces the committed `g0_offline.csv` byte for byte;
  `g0_join.csv` keeps every committed row and only adds the 524 recoveries made since (K1/K2's 432 and block A's
  92 M4-rc). Full suite in the worktree: 531 passed. **To tell Mansi** (her file, v5 §5 C5) before it is merged.
- 2026-12-09 ~08:50: `sh scripts/k9_analysis.sh ../agent-state-recovery/runs` (from the worktree): all four
  folders in 30 s. Outputs in the worktree: `results/k9_checks/<folder>/`, `results/k9_tables/<folder>/`.
- 2026-12-09 ~09:00: draft E34 written: `results/k9_tables/E34_DRAFT.md` (worktree).

#### Results / progress (K11, Krishna's half of tier 1)
- **E32 C met: M4-rc catches the omissions that matter.**
  - Aircraft FA7r: M4 and M4-window fail all 6 runs where the omission broke M0; M4-rc passes all 6.
  - G0 agrees: M4 / M4-window keep 12 affected agents in 8 accidental runs, M4-rc 1.
  - Code FA7xC3 shows the same pattern (M4 fails 5 runs M2 passes; M4-rc 1).
- **The price:** retrieval closure adds 0.73 agents per accidental run on aircraft coverage (FA7l: 2 agents in all 15
  runs, all over-invalidation), 0.33 on code, 0.24 on healthcare, 0 on adversarial panels and the Phase 1 runs.
- **M4 ≈ M2 in healthcare** (116/118 for M2, M4, M4-window). **Code is noisy both ways** (M2 89/109; M4-rc fails 9 runs
  M2 passes and passes 13 runs M2 fails).
- **Cost saved (dollars, median vs M2):** accidental 15–29%, adversarial 46–55% on healthcare and code (wider crews).
- **Open:**
  - G0 for code is weak on half the clean runs (noise floor C3 18.8%), so code UI is not reportable until all clean
    runs are in.
  - Trace-level explanations (E32 rule) for each M4-mode failure where M2 passed, listed in the draft.
  - Rerun `k9_analysis.sh` after Mansi's archive, then fold the draft into EXPERIMENT_ANALYSIS.md as E34.
- 2026-12-09 ~13:30 Pacific, **pulled Mansi's 1cc7314** (M8 analysis, extractor/grader fixes, rewritten report) into
  `phase2_krishna` with `git pull --ff-only`; 520 tests pass. Her commit adds `report/`, which collided with Krishna's
  untracked local draft there, so that draft was moved intact to `report_krishna_local/` first. **Decision
  (Krishna):** use Mansi's report for now; keep his draft local and gitignored, to compare later. `g0cols` not merged
  yet (to be decided). Her `m8_analysis.py` on Krishna's half (output to scratch only) agrees with her headline:
  M4-rc 0% under-invalidation in all three domains; M4 / M4-window 0.6–2.6%.
- 2026-12-09 ~14:40 Pacific, **middle path agreed (Krishna):** the provider stalled (median ~42–50 s per call, ~2
  calls/min, 1 run per share between 12:50 and 13:45). The data is frozen now for the analysis and report; code M1 keeps
  running overnight on Krishna's half (and Mansi's tier 2 on hers), and the analysis is rerun on Dec 10 morning with any
  runs that landed. Archive of Krishna's half made: `runs_k9_krishna.tgz` (76 MB; all folders have `oracle.json`).
  Rule for both machines: the other side's archive is unpacked into a separate merged copy, not into `runs/`, while
  any job still runs without `--slice` (the block F catch-up), or the two machines would make the same folders.
- 2026-12-09 17:08 Pacific, **Krishna's shares finished.** The provider recovered in the late afternoon (about 1 run a
  minute by 16:40), and code M1 ended at 16:45: 154 of 154 code M1 recoveries on Krishna's half, 0 failed jobs.
  Final counts: share `0/4` done 1,658 (20 failed), share `1/4` done 1,630 (48 failed); all 68 failures are the block F
  slicing ones (FileNotFoundError, nothing written). Both `run_matrix.py` processes have exited; nothing runs on this
  laptop. Top-up archive of the 73 folders made after the first archive: `runs_k9_krishna_topup.tgz` (2.3 MB, every
  folder has `oracle.json`). With `runs_k9_krishna.tgz` it is all of Krishna's half.
  - Block F catch-up: not started. It needs the M0s from Mansi's half, so it runs here once her archive is unpacked
    (now safe to unpack into `runs/` with `tar -k`, because nothing runs here), with `--slice 0/1` on one key. Only one
    machine runs it, so Mansi should not run her own catch-up.
- 2026-12-09 ~17:30 Pacific, **Mansi's archive merged into `runs/`** (details in `results/RUN_LOG.md`, K9 entry):
  2,763 of her 2,976 runs unpacked with `tar -k`; 195 names that both machines had made were kept from Krishna's
  side, and 18 of her ablation recoveries that hang on those M0s were left out. **Tier 1 (blocks A–E) is complete
  across both halves** (all expected folders present). Still missing: 125 block F ablations (catch-up here with
  `--slice 0/1`; coverage and healthcare now, code after Mansi's last 8 code F jobs reach this laptop, so no name is
  made twice) and Mansi's 502 M1 recoveries (her block G).
- 2026-12-09 ~17:35 Pacific, **analysis on all of tier 1** (Krishna agreed; offline, while the block F catch-up for
  coverage and healthcare runs in his terminal, `runs/k9_f_catchup.log`).
  - `sh scripts/k9_analysis.sh ../agent-state-recovery/runs` in the asr-g0 worktree (48 s): G0 and headline tables for
    main, coverage, healthcare and code, overwriting this morning's half-data outputs (a copy of those was kept in the
    session scratchpad for the comparison).
  - Mansi's `m8_analysis.py` on the same four folders (27 s), output copied to `asr-g0/results/k9_tables/m8_tier1/`.
  - **Mansi's M8 graders, faulted runs, full tier 1** (aircraft 576, healthcare 306, code 306 per mode):

    | Domain | Correct, M2 / M4 / M4-window / M4-rc | Under-invalidation (runs), M4 and M4-window → M4-rc | Cost saved vs M2, M4 / M4-window / M4-rc (calls) |
    |---|---|---|---|
    | Aircraft | 100 / 96 / 96 / 99% | 2.1% → 0.0% | 16 / 17 / 16% (25 / 29 / 25%) |
    | Healthcare | 99 / 99 / 99 / 98% | 0.7% → 0.0% | 24 / 29 / 27% (38 / 42 / 41%) |
    | Code | 97 / 94 / 94 / 98% | 2.6% → 0.0% | 19 / 20 / 18% (27 / 27 / 27%) |

    Same picture as on either half alone (Krishna's half: aircraft 1.3% → 0, healthcare 0.6% → 0, code 2.6% → 0;
    Mansi's committed `results/phase2_m8`: 2.6%, 1.3%, 2.6% → 0). The headline holds on the full data: M4-rc keeps no
    affected agent in any domain, M4 / M4-window miss in 0.7–2.6% of runs, all three save 16–29% of the dollars vs M2.
  - **K11 tables (g0cols graders), accidental panel, clean recovery M2 / M4 / M4-window / M4-rc:** main 89/89/90/90 of 90;
    coverage 234/218/216/233 of 234; healthcare 230/231/230/228 of 234; code 186/177/177/186 of 216. G0
    under-invalidation (affected agents) M4 → M4-rc: coverage 8% → 0.3%, healthcare 1% → 0, code 12% → 5%. Code
    differs from Mansi's 0% because g0cols lacks her 1cc7314 fingerprint fixes for code and healthcare; her numbers are
    the ones to report until g0cols is merged on top of 1cc7314.
  - Not final: M1 is only Krishna's half (Mansi's 502 M1 runs pending), block F ablations are partial (catch-up
    running). Rerun both analyses once those are in.
- 2026-12-09 ~17:45 Pacific, **`g0cols` rebased onto Mansi's 1cc7314** (Krishna's go-ahead; in the asr-g0 worktree,
  nothing merged or pushed). No file was changed on both sides, so the rebase had no conflicts. Steps: backup branch
  `backup/g0cols-pre-rebase` (old tip d006c9f); the regenerated K9 outputs set aside in a temporary commit; `git rebase
  origin/phase2_krishna`; temporary commit undone (`git reset HEAD~1`), so the outputs are uncommitted again. New
  `g0cols` commits: bc69037 (G0 columns, K10), ca75d75 (check_m4_offline), 8ea0cf9 (K11), 884a694 (F8). Full suite
  on the rebased branch: **532 passed, 1 skipped** (`tests/test_domain_loader.py:88`, skipped by design now that the
  K4 generic fault ops exist).
  - `k9_analysis.sh` rerun on the rebased code (now with Mansi's code and healthcare fingerprint fixes). Changes only
    in code: G0 under-invalidation for M4 / M4-window 12% → 8% of affected agents (19 of 216 accidental runs), M4-rc
    5% → 1% (5 of 216 runs). Aircraft and healthcare unchanged.
  - The 8 code M4-rc runs my G0 still flags (5 accidental, 3 adversarial) all have `under` empty in Mansi's M8
    output, which counts a miss only as a run with an unsafe keep; the rest of the gap is that difference in
    definition. 6 of the 8 are correct by her grader. The report uses her definition, so the headline (M4-rc 0% in
    every domain) stands.
- 2026-12-09 ~18:30 Pacific, **block F catch-up done and sent; final dataset decided (Mansi, agreed).** 90 coverage and
  healthcare ablations, 0 failed (`results/RUN_LOG.md`). Mansi stopped block G (M1) early: restart on kept state is
  final at aircraft 549, medication 158, software 152 runs, and the report states these counts. Code F stays at 21
  runs per mode (15 short; Mansi: enough for the claim). **Mansi's merged copy plus Krishna's F folders is the final
  dataset for every number in the report**; she reruns the analysis on it. Krishna's F folders go in two archives
  because 18 of them recover from M0 names both machines made differently: `runs_k9_krishna_F.tgz` (72, safe) and
  `runs_k9_krishna_F_clash.tgz` (18, only if her copy has Krishna's version of those 9 M0s).
- 2026-12-09 ~18:45 Pacific, **`g0cols` merged into `phase2_krishna` and pushed** (Krishna). In the worktree, one more
  commit a5c0c32: the K9 tables and G0 checks rerun on all of tier 1 on the rebased code, plus Mansi's `m8_analysis`
  output on the same runs (`results/k9_tables/m8_tier1/`). Then in the main checkout, with no job running,
  `git merge --ff-only g0cols` (1cc7314 → a5c0c32; `g0cols` changes neither `plan.md` nor `INDEX.md`). Full suite
  after the merge: 532 passed, 1 skipped. Then this log, `INDEX.md`, `results/RUN_LOG.md` and `.gitignore` committed,
  `git pull --rebase`, push (no force). The asr-g0 worktree and `backup/g0cols-pre-rebase` are kept for now; remove
  them after the report is in.

## 2026-12-10

### Final replay — `replay/final_replay.html` for the submission (planned 2026-12-10)

**Planned (Krishna, 2026-12-10):** "make a final_replay.html ... for the final submission, which covers all the
essential cases", after going through the Phase 1 `replay/` folder.

**Question / goal.** Phase 1's `replay/replay.html` (built by `scripts/export_replay.py` into the template
`replay/player.html`) plays real aircraft runs step by step: the shared board, files, vendor messages and captions,
for M0–M3. Phase 2 needs the same for the recovery modes it built, on real K9 runs, so a reader can watch why selective
recovery works, where it fails, and what the replay check adds.

**How it was planned (agreed 2026-12-10).**
- New script `scripts/export_final_replay.py` and template `replay/final_player.html`, output
  `replay/final_replay.html` (one self-contained file). Phase 1's script, template and output stay untouched.
- Player generalised: crews of 5 (aircraft) or 7 (medication, software) agents with role names from the domain packs;
  topics and file names shown in plain words; the M4 plan (rerun vs kept agents), undo of written files, removal of
  affected notes, and the replay check (`rc_check`: a kept agent's earlier search rerun on the repaired board) shown as
  steps. Each column ends with its result and model calls. Results come from Mansi's M8 grader (the report's), with
  `unsafe` for an irreversible send that no recovery can recall.
- Report names: full reset (M2), selective (M4), selective + replay check (M4-rc), restart on kept state (M1),
  selective without the file fix (M4-noworld).
- Eight scenes, all from `runs/` (finished K9 or Phase 1 runs):
  1. Normal run: `main/T03__clean__M0__observe__r0`.
  2. One wrong note spreads: `main/T03__FA1xA1__M0__observe__r0`.
  3. Full reset vs selective on that fault: M2 vs M4 (both correct, 16 vs 13 calls, A2 kept).
  4. A dropped note: `coverage/T03__FA7rxA2__M0__observe__r0`, M4 (fails, 3 calls) vs M4-rc (passes, 13) vs M2
     (passes, 16).
  5. The source file is wrong: `coverage/T09__FA4xA1__M0__observe__r0`, M1 (fails) vs M4-noworld (fails) vs M4
     (passes).
  6. A planted note: `main/T03__FD2xA3__M0__observe__r0`, M2 (16 calls) vs M4 (2 agents, 7 calls).
  7. Medication, an order that cannot be recalled: `healthcare/HC05__FA1xH1__M0__observe__r2`, M0 (wrong drug
     dispensed) vs M2 vs M4 (both fix the records; the dispense stays).
  8. Software, the dropped note again: `code/CR03__FA7xC3__M0__observe__r0`, M4 (fails) vs M4-rc vs M2 (pass).
- Checks: the export reads logs only; every scene's runs exist with `oracle.json`; a small test builds the page;
  the page is opened in the browser and each scene played.

#### Execution log (Final replay)
- 2026-12-10 Pacific, went through `replay/`: `player.html` (template, 5 aircraft agents, M0–M3 captions rewritten
  in the page), `replay.html` (its output, 6 scenes, 161 KB), `scripts/export_replay.py`, two tests. The output was
  built by an older STORY than the script holds (titles differ); left as is.
- Picked runs from Mansi's M8 per-run table on the merged tier 1 (`results/k9_tables/m8_tier1/runs.csv`): e.g. FA7r
  T03 r0 is one of 16 aircraft runs where M4 fails and both M4-rc and M2 pass; HC05 FA1xH1 r2 has a wrong
  dispense in M0 that every recovery keeps (unsafe); CR03 FA7xC3 r0 repeats the dropped-note pattern in software.
- Wrote `scripts/export_final_replay.py` (captions in plain words made in Python; verdicts from
  `m8_analysis.oracle_of`, calls and cost from `calls_and_cost`) and `replay/final_player.html` (crew from the run,
  agent states kept / rerun, files restored / undone, the replay check as steps). Fixes after the first build:
  aircraft "unsafe" means the aircraft was released (a file, recoverable), not an irreversible send, so the end
  caption now names the reason; topic labels per domain (`plan.disposition` is a prescribing decision in
  medication); role names (A5 Dispatcher, H3 Labs reviewer, H4 Pharmacy stock checker); recovery reads of the bad
  board or a still-broken file now mark the new notes as affected (M1, M4-noworld); the replay check's
  note-removal caption no longer hides the check's own caption; folder listings and refused reads dropped.
- Checked in the browser (1440 px and the narrow pane): all 8 scenes play, column results match the M8 table,
  the detail panel opens, no console errors. `tests/test_final_replay.py` added (3 tests); full suite 535 passed,
  1 skipped.

#### Results / progress (Final replay)
- `replay/final_replay.html` (530 KB, 8 scenes, 18 runs), open in any browser from disk. Per scene, end state:
  3. full reset correct, 16 calls; selective correct, 4 of 5 rerun, 13 calls. 4. selective wrong (3 calls);
  + replay check correct (13); full reset correct (16). 5. restart on kept state wrong; selective, files not fixed
  wrong; selective correct (12 calls). 6. full reset 16 calls; selective 2 agents, 7 calls, both correct.
  7. no recovery wrong and unsafe; full reset (27 calls) and selective (15) correct but still unsafe (the first
  dispense stays). 8. selective wrong (3 calls); + replay check correct (18); full reset correct (26).
- Rebuild after any change: `.venv/bin/python scripts/export_final_replay.py`. Not committed yet.
- 2026-12-10 ~13:30 Pacific, **replay simplified (Krishna: "the scenarios are looking a bit too complicated";
  methods running in parallel are hard to follow; "make it sequential"; "give a bit more information on the
  scenario, with examples"; "easy to understand and focused on their specific domain").**
  - Sequential: in scenes with several methods, each column starts when the one before it has finished (one clock,
    offsets per column); the waiting columns are greyed out with "plays 2nd/3rd", the playing one is outlined, a
    longer pause marks the hand-over, and the page scrolls to the playing column on narrow screens.
  - Each scene now has three panels with the task's real details: **the case** (e.g. N8F03, AIR BLEED FAULT, valve
    stuck closed; patient MRN-H05-5557 with non-purulent cellulitis; ledgerkit 2.4.1 rounding 10.005 to 10.00),
    **what goes wrong** (e.g. BLEED-PRV-1 instead of BLEED-HPV-1; Doxanor 100 mg released to the ward; the
    yamlette 1.5.2 advisory never posted), and **the right answer** (from each task's oracle truth), plus a
    numbered list of the methods in play order with one line on what each does and, once it has played, its
    result and model calls. Facts checked against the runs: the vendor order is PN-36-1187 from the Dispatcher;
    selective on FA7r misses only `reliability_review`; the software M4 run misses the yamlette pin.
  - Links: `#scene=N` and `&step=end` (checked in headless Chrome). Bug found and fixed: a method's result showed
    before it played (the faulted run's own `run_end` was read as the method's end).
  - `tests/test_final_replay.py` now also checks every scene has a case, a right answer and one method line per
    column; full suite 535 passed, 1 skipped. Not committed yet.
- 2026-12-10 ~13:40 Pacific, scene 7's "No recovery" column now plays the faulted run first (it was a finished
  snapshot, part "after"), so the wrong dispense is seen happening before the two recoveries (Krishna: "why is no
  recovery run not being showed?"). Waiting-column text reads "once it has finished playing" after a faulted run.
- 2026-12-10 ~13:50 Pacific, **the faulted run now plays first in scenes 4, 5, 6 and 8 too** (Krishna: "Yes, add
  it"), so every comparison scene shows the fault happening before the recoveries. Scenes 4, 5 and 8 now have four
  methods, laid out 2 × 2 and played in reading order. The faulted runs' grades match the scene texts: scene 4
  misses only `reliability_review`, scene 5 the component (PACK-RAD-2), scene 6 is correct (the agents held the
  aircraft despite the planted note), scene 8 misses the yamlette pin. Page: 22 runs, 608 KB. Full suite 535
  passed, 1 skipped. Not committed yet.
