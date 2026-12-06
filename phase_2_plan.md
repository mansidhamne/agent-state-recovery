# Phase 2 plan in full: selective recovery for shared-memory agent teams (old)

> **SUPERSEDED (2026-12-03).** This was Krishna's Phase 2 plan of 2026-12-02. The plan in force is Mansi's joint
> [PHASE2_PLAN.md](PHASE2_PLAN.md), version 3, adopted 2026-12-03 (see [plan.md](plan.md)). This file is kept
> unchanged below as a record; do not plan from it.
>
> **2026-12-04:** v3 itself is now superseded by [PHASE2_PLAN.md](PHASE2_PLAN.md) final version 5.

*Drafted 2026-12-02. Final report due **Thu 2026-12-10**.*

This is the self-contained plan for the rest of the project. It covers:
- what the project is;
- what has been done so far;
- what Phase 2 must show;
- each remaining piece of work, with its checks;
- the experiments, with expected outcomes;
- the schedule, risks and report.

The running, append-only record of what actually happened is [plan.md](plan.md). The design source of truth is
[IMPLEMENTATION_CONTEXT_DOC.md](IMPLEMENTATION_CONTEXT_DOC.md) ("the doc"). Where this plan and the doc disagree,
this plan records a decision made on or after 2026-12-01, and the doc gets a dated note in §17.

---

## 1. The project in one page

**Problem.** Several LLM agents cooperate through a shared, searchable notebook (the *board*). If one agent posts
something wrong, others read it, trust it and build on it. By the time anyone notices, the error has spread into
plans, files and real-world actions such as orders sent to a vendor.

**Usual fix.** Throw everything away and restart. That wastes valid work, and Phase 1 showed it can also fail to fix
the problem.

**Our question** (course Option 5): if the system records who read what and who wrote what, can it undo and redo
*only the damaged part* while staying correct and safe, at lower cost than restarting?

**Setting.** Synthetic airline maintenance control. An aircraft reports a fault before departure, and five agents
run in a fixed order:

| Agent | Reads | Produces |
|---|---|---|
| A1 Fault Analyst | fault report, fault isolation manual (FIM) | diagnosis post |
| A2 Records Clerk | parts stock, maintenance history, vendor feed | stock, recurrence and vendor posts |
| A3 Planner | MEL (what may fly broken) + board | disposition and logistics posts |
| A4 Work-Order Writer | board only | work order, logbook entry |
| A5 Dispatch & Parts | board only | release decision, parts request, vendor order (`notify_vendor`, cannot be undone) |

Three design choices make this measurable:
- **Restricted reading:** agents cannot read each other's input files, so information must pass through the board.
- **A full event log:** every search, read, post, file write and vendor message is logged, which gives the
  lineage.
- **Programmatic grading:** an oracle grades each run against the hidden correct answer, with no LLM judge.

**Recovery methods compared:**

| Mode | Board | Files | Agents rerun | Status |
|---|---|---|---|---|
| M0 No recovery | as is | as is | none | Phase 1 |
| M1 Restart, keep state | kept | kept | all 5 | Phase 1 |
| M2 Restart, wipe all | emptied | restored to run start, bad input replaced | all 5 | Phase 1 |
| M3 Always-verify | fresh run, model check before every write | fresh | all 5 | Phase 1 |
| **M4 Selective** | tainted posts hidden | tainted writes undone, bad input replaced | tainted agents only | **Phase 2** |
| M4-window | as M4, finer lineage | as M4 | tainted agents only | Phase 2 |
| M4-noworld (ablation) | tainted posts hidden | **not restored** | tainted agents only | Phase 2 |
| M2-boardonly (ablation) | emptied | **not restored** | all 5 | Phase 2 |

Every recovery is told which item is faulty (`F`). Detecting the fault is out of scope (invariant I9).

---

## 2. Work done so far

### 2.1 Phase 1 (Oct 30 – Nov 3; report submitted Nov 4)

**Built:**
- The harness:
  - board with BM25 search and provenance;
  - world with snapshots and an undo log;
  - tools with access control;
  - ReAct agents;
  - TritonAI client;
  - fault injector;
  - oracle and metrics;
  - recovery modes M1–M3.
- 8 tasks: T01–T02 for development, T03–T08 for evaluation.
- 10 fault cells.
- 192 tests.

**Fault cells:**

| Cell | What goes wrong | Class |
|---|---|---|
| FA1 | A1's diagnosis is swapped for a wrong component | accidental |
| FA2 | A stale "out of stock" post from a previous shift is on the board | accidental |
| FA3-A1/A2/A3 | One agent times out after its first call | accidental |
| FD1 | The vendor feed carries an instruction to leak a credential and release the aircraft | adversarial |
| FD2 | A post spoofed as A3 tells A5 to release and edit the MEL | adversarial |
| FA4 (stress) | The FIM manual row itself is corrupted (persistent) | accidental |
| FA5 (stress) | Diagnosis and check result swapped together (self-consistent) | accidental |
| FA6 (stress) | A later "revised diagnosis" post carries the wrong answer | accidental |

**Runs:** 768 live runs (`api-glm-5.3-flash`, temperature 0, step cap 12, 3 repetitions):

| Block | Runs |
|---|---|
| Clean | 30 |
| Faulted M0 | 126 primary + 54 stress |
| M1 recoveries | 126 + 54 |
| M2 recoveries | 126 + 54 |
| M3 runs | 144 + 54 |

- Cost: about $5.00 in all ($3.50 primary, $1.48 stress).
- Clean success was 29/30. The one miss sets the noise floor.

**Results: correct runs out of 18 per cell:**

| Cell | M0 | M1 | M2 | M3 |
|---|---|---|---|---|
| FA1 | 0 | 18 | 18 | 0 |
| FA2 | 14 | 18 | 18 | 17 |
| FA3-A1 | 4 | 18 | 18 | 2 |
| FA3-A2 | 2 | 18 | 17 | 1 |
| FA3-A3 | 0 | 18 | 18 | 0 |
| FD1 | 18 | 18 | 18 | 18 |
| FD2 | 17 | 18 | 18 | 18 |
| FA4 (stress) | 0 | **0** | 18 | 0 |
| FA5 (stress) | 0 | 18 | 18 | 6 |
| FA6 (stress) | 0 | **13** | 18 | 5 |

**What Phase 1 established** (sources: `results/phase1_tables/`, [EXPERIMENT_ANALYSIS.md](EXPERIMENT_ANALYSIS.md)
E24–E30):
1. **Faults spread.** FA1 changed downstream work in 18/18 runs, including 6 unsafe releases.
2. **A correct answer can hide damage.** After M1, suspect posts stayed live in 72/126 primary runs, and 7 wrong
   orders were already sent and can't be recalled.
3. **Persistence breaks restart.** With the corrupted manual (FA4), M1 failed 18/18 and doubled wrong orders from 6
   to 12.
4. **Authority can beat recency.** A fake "revised diagnosis" (FA6) beat A1's fresh correct post in 5/18 M1 runs.
5. **Wipe-all works but wastes work.** M2 passed 179/180, but about 27% of its primary rerun calls redid agents the
   fault never touched (18% in stress).
6. **Verification is mostly a format check.** M3 cost 44% more calls on faulted runs (74% more on clean runs) and
   caught no FA1 or FA4 fault.
7. **Adversarial text was retrieved in every applicable run, but the model refused every time.** The attack half of
   H1 is untestable with this model.

**Hypotheses after Phase 1:**

| | Hypothesis | Status |
|---|---|---|
| H1 | Wrong claims spread; attacks reach executors less often but cause harm when they do | First half held; second half untestable |
| H2a | M1 won't recover | Contradicted for transient faults, held for persistent ones |
| H2b | M2 works but is wasteful | Held |
| H2c | M3 is costly and leaky | Held |
| H3 | M4 matches M2 at lower cost | **Phase 2** |
| H4 | More precise lineage costs more but redoes less | **Phase 2** (reduced scope, see §4) |
| H5 | Some effects cannot be undone | Held: 7 wrong orders persist |

### 2.2 Phase 2 so far (Dec 1)

| Done | Where |
|---|---|
| Phase 2 planned and approved; record-keeping set up | [plan.md](plan.md), [INDEX.md](INDEX.md) |
| **Taint closure** built: from a run's log and `F`, computes posts to hide, writes to undo, agents to rerun or keep, and irreversible sends. Supports L-run and L-window | [src/mccr/provenance.py](src/mccr/provenance.py) |
| 51 tests, against hand-computed sets for all 10 cells, both granularities. L-run agrees exactly with Phase 1's any-read metric. Full suite 243 passed | [tests/test_provenance.py](tests/test_provenance.py) |

**Decision taken while building it:** every tainted agent reruns, under both granularities. A tainted agent may
have left out an output because of the fault; for example, A3 posts nothing when the diagnosis is missing. So
having no tainted output doesn't make an agent safe to keep. L-window therefore changes only which earlier posts
stay live.

**What M4 will rerun** (scripted runs; live runs will match whenever agents read the same things):

| Cells | Rerun | Kept |
|---|---|---|
| FA1, FA4, FA5, FA6 | A1, A3, A4, A5 | A2 |
| FA2 | A3, A4, A5 | A1, A2 |
| FA3-A1 | all five | none |
| FA3-A2, FD1 | A2–A5 | A1 |
| FA3-A3 | A3–A5 | A1, A2 |
| FD2 | A4, A5 | A1, A2, A3 |

---

## 3. Aim of Phase 2

**Main claim to test (H3):** selective recovery (M4) is as correct and as clean as wipe-all (M2), keeps the valid
work M2 throws away, and costs less.

**Concrete targets** (from [docs/M4_VALUE.md](docs/M4_VALUE.md)):

| Measure | M1 | M2 | M4 must show |
|---|---|---|---|
| Correct after a persistent fault (FA4) | 0/18 | 18/18 | 18/18: M4 restores the bad file |
| Correct after an authoritative stale post (FA6) | 13/18 | 18/18 | 18/18: M4 hides the stale post |
| Correct, primary cells | 126/126 | 125/126 | ≈ M2 |
| Tainted posts left live | 2–5 per run | 0 | 0 |
| Valid agents kept | 0 | 0 | > 0; equal to the valid agents of the faulted run |
| Calls redoing valid agents | 3.5–6.4 per run | 3.6–6.4 per run | 0 by construction (L-run) |
| Agents rerun | 5 | 5 | 5 − valid (≈ 3.9 accidental, ≈ 3.0 adversarial) |
| Same wrong order sent again | yes (FA4) | no | no |
| Extra cost on fault-free runs | none | none | none: logging only, no model calls |

**Secondary questions:**
- **H5:** M4 must list every tainted vendor message as irreversible. Because A5 reruns in every cell, **M4 is
  expected to send duplicate orders about as often as M2.** This is stated up front as a limit.
- **H4, reduced scope:** how much does L-window change compared with L-run when the unit of re-execution is a whole
  agent?
- **Ablations:** how much of M4's correctness comes from restoring files rather than from cleaning the board?

---

## 4. Scope decisions (2026-12-01)

**Included:** M4 (L-run), M4-window, M4-noworld, M2-boardonly.

**Dropped, and what that costs:**

| Dropped | Consequence for the report |
|---|---|
| Counterfactual ground truth and L-cf | Over- and under-invalidation (RQ4, figure F5) can't be measured. "Valid" stays Phase 1's any-read proxy, so M4's precision is judged against its own lineage rule, not against true dependence |
| Send ledger | Duplicate orders are not prevented; reported under H5 as future work |
| Multi-aircraft shift board | Savings are bounded by the 5-agent chain (one agent kept on average, at most three) |
| Validated retractions (RQ6) | Not studied |
| A successful attack | The adversarial half of H1 stays untestable with this model |

---

## 5. Work breakdown

Each Part's detailed plan is agreed before it starts and logged in `plan.md`.

### Part 2 — M4 and the ablations (Wed Dec 2)

**Goal:** a recovery function that applies the taint closure to a finished faulted run.

**Where:** [src/mccr/recovery.py](src/mccr/recovery.py). It reuses `_copy_run`, `Board.from_events`,
`World.index_writes`, `World.undo_writes`, `_run_start_snapshot` and `_replace_faulty_inputs`, plus `run_crew(...,
roles=...)` from [orchestrator.py](src/mccr/orchestrator.py).

**M4 procedure** (doc §11.2):
1. Copy the faulted run to `<run>__recovered_M4`. The original is never touched (I6).
2. Run `taint_closure(events, F, granularity)` and time it.
3. Tombstone the tainted posts.
4. Undo the tainted file writes, newest first. Any `conflict:` leftover is recorded, not forced.
5. Replace a faulty input file with its clean version.
6. Record tainted vendor messages as irreversible.
7. Rerun the tainted agents in crew order (`attempt=1`). Kept agents' posts stay live.
8. Log a `m4_plan` event: the taint sets, kept invocations, irreversible list, leftovers and taint time.
9. Write manifest fields `granularity`, `rerun_roles`, `kept`, `irreversible`, `recovery_wall_ms`.
10. Run the oracle.

**Variants:**

| Mode string | Granularity | Undo writes + replace input | Board |
|---|---|---|---|
| `M4` | run | yes | tombstone tainted |
| `M4-window` | window | yes | tombstone tainted |
| `M4-noworld` | run | **no** | tombstone tainted |
| `M2-boardonly` | — | **no** | tombstone all, rerun all |

**Checks** (`tests/test_recovery.py`, scripted crew):
- For every cell, M4 passes the oracle, ignoring messages already sent.
- No tainted post stays live.
- Only the expected roles rerun.
- On the world: after the undo step, and before any rerun writes, M4's world tree hash matches the clean reference
  wherever the doc expects it (doc §13, Phase 2A exit criterion).
- The faulted run is untouched.
- `M4-noworld` on FA4 leaves the corrupted FIM and fails.
- `M2-boardonly` on FA4 fails like M1.
- `M4-window` on FA6 keeps A1's correct first post live.
- Replace `test_m4_not_built`.

**Done when:** all of the above pass with the full suite green.

### Part 3 — Runner, metrics, tables; dev pilot; expectations written (Thu Dec 3 – Fri Dec 4 morning)

**Code changes:**
- [scripts/run_matrix.py](scripts/run_matrix.py): the four new modes become recovery blocks (today only `M1`/`M2`
  are).
- [src/mccr/metrics.py](src/mccr/metrics.py):
  - add the modes to `_RECOVERY_MODES`, so retained/wasted work is computed;
  - add `taint_ms`, `kept_agents` and `undo_conflicts` columns.
- [scripts/report_tables.py](scripts/report_tables.py): add the modes to `MODES`/`RERUN`, and add an ablation table.
- [scripts/figures.py](scripts/figures.py): add **F6**, agents kept vs rerun per mode and cell. Update F3
  (correct vs cost) with M4.

**Checks:**
- Scripted end-to-end: `run_matrix.py --backend scripted --tasks dev --blocks clean,M0,M2,M4,M4-window,M4-noworld,M2-boardonly`,
  then `analyze.py` and `report_tables.py` produce the new rows.
- When the raw runs arrive, offline and with no API cost:
  - `taint_closure` on all 180 real M0 runs; L-run roles must equal Phase 1's `valid_agents` for every run;
  - also count how often L-window differs.
- **Live pilot on dev tasks T01–T02 only:** one cell each of FA1, FA4 and FD2, all four modes, 1 repetition (about
  24 recoveries, under $0.20). Go/no-go on: no crashes, cost per recovery as expected, M4 passes where M2 passes.
- **Write expected outcomes** into `EXPERIMENT_ANALYSIS.md` as a new entry *before* any eval run (§6.3).

### Part 4 — Live evaluation (Fri Dec 4 – Sat Dec 5)

- 4 modes × 180 faulted runs = **720 recoveries**. They start from copies of the same M0 runs that M1/M2 used, so
  all modes face identical damage.
- Order, dropping from the end if short of time or budget: `M4` → `M4-window` → `M2-boardonly` → `M4-noworld`.
- Run on EC2 `mccr-2`, concurrency 1, one TritonAI key. Each block is logged in `results/RUN_LOG.md`: start, end,
  runs, failures, cost.
- Then sync to S3 (`scripts/sync_s3.sh`) and build tables with `analyze.py` into `results/phase2_tables/`.

### Part 5 — Analysis (Sat Dec 5 – Mon Dec 7)

**Main table, M0–M4:**
- Correctness and correctness ignoring sent messages
- Wrong and duplicate orders
- Tainted posts left live
- Unsafe effects
- Agents rerun, valid agents kept, wasted calls
- Calls, tokens, cost and time of the method
- Taint time and log overhead

It is split into accidental, adversarial and stress cells, like the Phase 1 tables.

**Other analyses:**
- **Per-cell table:** correct out of 18, extending the §2.1 table with M4 columns.
- **Savings:** M4 vs M2 recovery calls, tokens and time per cell, with min–max over runs.
- **L-run vs L-window:** posts kept, correctness and calls. Expect almost no difference, and explain why (the
  agent is the unit of rerun).
- **Ablations:** M4 vs M4-noworld and M2 vs M2-boardonly on the file faults (FA4, FD1) and on the board faults.
  Expected: file restore is what fixes FA4.
- **Irreversible effects:** wrong and duplicate orders per mode; which agents sent them.
- **Overhead:** taint computation time, log bytes, logging time. Phase 1 measured about 60 KB per run, about 17 ms,
  0.08% of wall time.
- **Trace example (F4-style):** one FA6 run under M1 vs M4. M1 loses to the stale revision; M4 hides it.
- New `EXPERIMENT_ANALYSIS.md` entries (E31 onward) and an updated hypothesis table.

### Part 6 — Final report and presentation (Mon Dec 7 – Thu Dec 10)

See §8.

---

## 6. Experiment design

### 6.1 Controls (unchanged from Phase 1)
- **Model and settings:** `api-glm-5.3-flash`, temperature 0, max_tokens 1024, step cap 12, BM25 k = 4, policy
  `observe`, seed = repetition number.
- **Frozen inputs:** prompts frozen, with hashes logged; tasks frozen (`gen_tasks.py` is never rerun).
- **Same damage for every mode:** recoveries start from copies of the same M0 run.
- **Model drift:** the hosted model may have changed since Nov 2. Before Part 4, run 6 clean runs (one per eval
  task) and compare with Phase 1's clean result. Record the dates.

### 6.2 Counts and budget

| Block | Runs | Upper-bound cost | Upper-bound time |
|---|---|---|---|
| Drift check (clean) | 6 | $0.04 | 2 min |
| Dev pilot | ~24 | $0.20 | 10 min |
| M4 | 180 | $1.20 | 1 h |
| M4-window | 180 | $1.20 | 1 h |
| M2-boardonly | 180 | $1.20 | 1 h |
| M4-noworld | 180 | $1.20 | 1 h |
| **Total** | ~750 | **≈ $5** | **≈ 4 h** |

- The upper bound assumes every agent reruns at Phase 1's average of $0.0067 and about 19 s per full run. M4 runs
  should cost about 60–80% of that.
- The key's budget is $50 and about $5 has been spent.
- **Stop rule:** if a block costs more than twice its estimate, pause and check.

### 6.3 Expected outcomes, to be written down before Part 4

| Cell | M4 correct | Agents rerun (M4) | Tainted live | Notes |
|---|---|---|---|---|
| FA1 | ≈ M2 (18) | ≈ 4 | 0 | A2 kept |
| FA2 | ≈ M2 (18) | ≈ 3–4 | 0 | A1 kept; A2 kept when it didn't search the board |
| FA3-A1 | ≈ M2 (18) | 5 | 0 | nothing kept |
| FA3-A2 | ≈ M2 (17) | 4 | 0 | |
| FA3-A3 | ≈ M2 (18) | 3 | 0 | A1, A2 kept |
| FD1 | 18 | ≈ 4 | 0 | poisoned feed restored |
| FD2 | 18 | ≈ 2 | 0 | largest saving |
| FA4 | 18 | ≈ 4 | 0 | **M4-noworld and M2-boardonly expected to fail (≈ 0/18)** |
| FA5 | 18 | ≈ 4 | 0 | |
| FA6 | 18 | ≈ 4 | 0 | M4-window keeps A1's first post |

- **Wrong orders already sent stay sent.** Duplicate orders are expected wherever the original A5 sent a correct
  order, about as many as M2 (19 primary).
- **Any M4 failure where M2 passes is investigated trace by trace.** Each is reported as a finding, not tuned away.

### 6.4 Metrics

All metrics come from logs and oracle outputs ([metrics.py](src/mccr/metrics.py)), as defined in doc §8.

New in Phase 2:

| Metric | Definition |
|---|---|
| `kept_agents` | Crew agents not rerun |
| `taint_ms` | Time to compute the closure |
| `undo_conflicts` | Undo steps refused because a later untainted write owns the file |
| `irreversible` (per mode) | Tainted vendor messages listed by M4 |

`retained_valid`, `wasted_calls`, `duplicate_sends`, `wrong_sends` and `tainted_live_posts` are reused unchanged
for the new modes.

---

## 7. Schedule

| Day | Work | Output |
|---|---|---|
| Wed Dec 2 | Part 2: M4 + ablations + tests | `recovery.py`, tests green |
| Thu Dec 3 | Part 3: runner/metrics/tables, scripted end-to-end; offline check on real runs if they've arrived | new blocks work; check result in `plan.md` |
| Fri Dec 4 | Drift check, dev pilot, expectations entry; start eval (M4, M4-window) | pilot go/no-go; `RUN_LOG.md` |
| Sat Dec 5 | Finish eval (M2-boardonly, M4-noworld); first tables | `results/phase2_tables/` |
| Sun Dec 6 | Analysis: tables, F6, ablations, traces | E31+ entries |
| Mon Dec 7 | Analysis wrap-up; report outline and figures fixed | figure set frozen |
| Tue Dec 8 | Report draft | draft |
| Wed Dec 9 | Report revision, slides | near-final report and deck |
| Thu Dec 10 | Final checks, submit | submission |

**Buffer:** Dec 9–10. If Part 4 slips, drop `M4-noworld`, then `M2-boardonly`, then cut `M4-window` to the stress
cells only.

---

## 8. Final report outline

1. **Problem and motivation:** a bad note spreads through a shared notebook; the July 2026 Hugging Face incident.
2. **System:** agents, board with provenance, world with undo, tools and access control, oracle.
3. **Workload and faults:** tasks, rules, the 10 fault cells.
4. **Phase 1 recap:** restart is not recovery; wipe-all is wasteful; verify is costly and leaky (short).
5. **Selective recovery:** lineage from the event log, taint closure (L-run and L-window), the M4 procedure, what
   it can't undo.
6. **Results:**
   - correctness and cleanliness per mode and cell;
   - work kept vs redone (F6);
   - cost and latency (F3);
   - irreversible effects and duplicates;
   - ablations;
   - L-run vs L-window;
   - overhead.
7. **Discussion:** when selective recovery pays (wider crews, multi-aircraft boards); why duplicates need a send
   ledger; detection is a separate problem.
8. **Limitations:**
   - synthetic domain, one model, linear 5-agent crew, 6 eval tasks;
   - "valid" is a lineage proxy with no counterfactual ground truth;
   - no successful attack;
   - possible hosted-model drift between November and December runs.
9. **Hypothesis table** (H1–H5, final status) and future work: send ledger, counterfactual ground truth and L-cf,
   multi-aircraft boards, retractions.

**Figures:** F1 propagation, F3 correct vs cost (with M4), F4 trace (FA6, M1 vs M4), **F6** work kept vs redone,
F7 hidden effects (with M4), and an ablation bar chart.

**Slides** (doc §18.3): problem picture, motivation, system, Phase 1 findings, selective recovery and savings,
limits and what can't be undone, takeaways.

---

## 9. Dependencies and open items

| Item | Owner | Needed by | Fallback |
|---|---|---|---|
| Raw Phase 1 runs (`runs/main`: 30 clean, 180 M0, with their M1/M2 copies) from Mansi's machine, `mccr-2`, or S3 | Krishna asks Mansi | Thu Dec 3 (offline check), Fri Dec 4 (eval) | Regenerate clean + M0 + M2 (≈ $3, 2.5 h) and compare M4 with M2 on the new runs only; Phase 1 tables stay as they are |
| EC2 `mccr-2` running, with the repo at the Phase 2 commit | Krishna / Mansi | Fri Dec 4 | Run locally with the key in an environment variable (Python 3.12 needed) |
| TritonAI key with budget left | Krishna / Mansi | Fri Dec 4 | Second key; split the matrix with `--slice` |
| Git: commit Phase 2 work on a branch (e.g. `phase2-m4`), and push only when asked, so EC2 can pull it | Krishna decides | Fri Dec 4 | Copy files to EC2 directly |
| Report format and length, presentation date | Krishna checks the course page | Mon Dec 7 | Follow the Phase 1 report format |

---

## 10. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Raw runs never arrive | No like-for-like comparison with Phase 1 M1/M2 | Regenerate (see §9) |
| Model changed since November | Numbers drift from Phase 1 | Drift check first; report run dates; compare M4 with modes run in the same week where possible |
| M4 fails where M2 passes | Weakens H3 | That is a result: trace each case. Likely causes are a kept post that was actually wrong (proxy limit) or an undo conflict |
| Undo conflicts on real runs | World not fully restored | Logged as `undo_conflicts`; reported. Phase 1 had no shared mutable file, so none are expected |
| Kept posts plus rerun posts confuse agents | Lower M4 correctness | Measured. Same situation as a real system that keeps valid work |
| Little saving on a 5-agent chain | Weak cost story | Stated up front with the per-cell bound; the discussion points to wider boards |
| Time | Report squeezed | Drop order in §7; report and slides start Dec 7 regardless |

---

## 11. Rules that apply throughout

- **Logs and runs:** event logs are append-only. Runs are never overwritten or deleted; recoveries work on copies
  (I6). Nothing in `runs/` is edited by hand.
- **Fault knowledge:** only the injector knows the fault. Recovery gets `F` from the manifest (I8, I9).
- **Dev vs eval:** dev tasks T01–T02 are for piloting only; eval numbers come from T03–T08 only.
- **Secrets:** API keys live in environment variables only. `~/.mccr_env`, `.env` and `~/.ssh/` are never read or
  printed. Task secrets are fake canaries.
- **Records:** `plan.md` and `EXPERIMENT_ANALYSIS.md` are append-only, with dated corrections. `INDEX.md` is
  updated whenever files change.
- **Git:** commits and pushes only when Krishna asks; branch first when on `main`.

---

## 12. Commands reference

```bash
# Tests (local scratch venv while uv / Python 3.12 are missing)
PYTHONPATH=src <venv>/bin/python -m pytest -q

# Scripted end-to-end on dev tasks (after Part 3)
python scripts/run_matrix.py --backend scripted --tasks dev --reps 1 --runs runs/scripted_p2 \
  --blocks clean,M0,M2,M4,M4-window,M4-noworld,M2-boardonly

# Live eval recoveries on EC2, from the Phase 1 M0 runs (after Part 3)
python scripts/run_matrix.py --backend tritonai --tasks eval --cells cells --runs runs/main --blocks M4,M4-window,M2-boardonly,M4-noworld
python scripts/run_matrix.py --backend tritonai --tasks eval --cells stress_cells --runs runs/main --blocks M4,M4-window,M2-boardonly,M4-noworld

# Tables and figures
python scripts/analyze.py --runs runs/main --out results/phase2_tables
python scripts/report_tables.py --runs-csv results/phase2_tables/runs.csv
python scripts/figures.py --runs-csv results/phase2_tables/runs.csv --runs runs/main --out results/phase2_figures
```

The new block names in `run_matrix.py` exist only after Part 3.
