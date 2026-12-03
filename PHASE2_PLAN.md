# Phase 2 plan — joint version (Mansi + Krishna)

*Version 2, 2026-12-02 evening. **This is the only Phase 2 plan.** It replaces Krishna's `phase_2_plan.md` (Dec 2) and Mansi's first `PHASE2_PLAN.md` (Dec 2). It keeps Krishna's structure, Part numbering, record-keeping (`plan.md`, `INDEX.md`) and finished work. It adds what the assessment rubric needs that neither draft fully covered. Final report and code are due **Thu 2026-12-10**.*

What happened day to day goes in `plan.md` (append-only). The design reference stays `IMPLEMENTATION_CONTEXT_DOC.md` ("the doc"). Read its **§4.2 assessment checklist** first. Where this plan and the doc disagree, this plan is the decision, and the doc gets a dated §17 note.

---

## 0. What changed from the two drafts, and why

| Change | Reason |
|---|---|
| **Reuse validation and ground truth are back in scope**, built offline from fingerprints with 0 API calls (§4) | The assignment says to "check that selectively reused results really remain valid", and the rubric asks for "the tradeoff between recovery precision and bookkeeping overhead". Without ground truth, "wasted calls = 0" is true by definition rather than measured |
| **L-window gets a completeness rule** that keeps an agent whose required outputs were all written before its first tainted read (§3.2) | Under "every tainted agent reruns", M4-window would match M4 in almost every run. With this rule it differs in a meaningful way, and it keeps A1 in FA6 (the FA6 win). Ground truth then tells us whether that extra precision is safe |
| **Ablations run only where they can differ:** M4-noworld and M2-boardonly on FA4 and FD1 (36 runs each), not 180 | Both skip the file restore, and only those two cells have a faulty file. Saves about 2 hours of live runs for nothing lost |
| **Added: send ledger (`M4-ledger`)** | The only mechanism that can reduce duplicate orders, about 3 hours of work. Turns H5 into a measured mechanism instead of future work |
| **Added: L-cf on a 72-run subset** | Gives a third point on the precision vs cost curve (figure F5) |
| **Added: same-week M2 subset (60 runs)** | Guards against model drift: M4 vs M2 is also compared within the same week |
| **Added: scripted compromise demo** | The live model refuses every attack, so "unauthorized actions" and "what cannot be undone" have no successful case. The scripted crew obeys injected text, so it can show M4 undoing an MEL edit and listing a leaked canary as irreversible. Clearly labelled as a demonstration, never a measurement (D11) |
| **Added: overhead microbenchmark** | `Board._parents` scans the whole log on every post, which makes it quadratic in log size. Measuring closure and logging cost on large synthetic logs is a cheap systems result |
| **Diary numbering starts at E32** | E31 (Nov 3, "Phase 2 assignment requirements") exists in Mansi's copy and was never pushed |

---

## 1. Standing out: the scorecard we're aiming for

Every rubric item maps to a specific piece of evidence. We check this table before submitting.

| Rubric / assignment item | Our evidence | Where |
|---|---|---|
| Recovered correctness | Pass rate per mode × cell, n=18, Wilson 95% CIs, paired M4 vs M2 | Table R1, F3 |
| Unauthorized actions | Unsafe-op bits per mode; live attacks declined (H1 limit); scripted compromise demo shows attempted and applied actions and their repair | Table R1, demo trace D1 |
| Recomputed stages | Agents rerun per mode × cell | F6 |
| Retained valid work | Agents kept **and** confirmed valid by fingerprint ground truth | F6, Table R3 |
| Recovery latency | Breakdown: closure, undo/restore, reruns; sequential subset | Table R4 |
| Inference cost | Calls, tokens and $ per recovery, paired savings vs M2 with bootstrap CI | Table R2, F3 |
| Tracking overhead | Log bytes and logging ms on clean runs; closure ms; microbenchmark up to 10^5 events | Table R4, F8 |
| Reused results really valid | Each kept invocation checked against the clean reference set; every failure listed by name; stale-view check | Table R3 |
| Detection kept separate from recovery | F given from the manifest (I9); M3 reported as prevention, not recovery | Method §, R1 |
| Meaningful propagation paths | F1 heatmap (Phase 1) + exposure vs changed-behaviour split | F1 |
| Shared-state dependencies | Board, file versions, invocations and sends all in the DAG; FA4 (persistent file), FA6 (authoritative stale post) | F4 trace, R1 |
| Precision vs bookkeeping tradeoff | L-run vs L-window vs L-cf: over- and under-invalidation against extra calls and logging bytes | **F5** |
| Effects that can't be undone | Wrong and duplicate orders per mode; ledger suppressions and compensations; canary leak in demo | F7, R5 |
| Where selective recovery succeeds and fails | Per-cell savings ceiling from the DAG shape; every M4 failure traced | Discussion |
| Deliverables | Workflow, harness, mechanism, traces, analysis, run instructions, tagged release | §9 |

---

## 2. Where things stand (Dec 2)

| Item | State | Owner |
|---|---|---|
| Phase 1 harness, 768 live runs, report | Done (Nov 4) | both |
| `provenance.py` (L-run, L-window) + 51 tests; full suite 243 passed | **Done**, in Krishna's copy | Krishna |
| Doc §4.2 checklist, E31, ANALYST_GUIDE pointer, Phase 1 report sources | Done but **uncommitted** in Mansi's copy | Mansi |
| Raw runs `runs/main` | On EC2 `mccr-2` at `~/mcc-recovery/runs/main` (E23, E24). The Mac copy from Nov 3 isn't in either repo folder | Mansi |
| M4 + ablations (Part 2) | In progress Dec 2 | Krishna |

---

## 3. Method

### 3.1 The dependency graph (built, `provenance.py`)

Nodes are invocations, posts, file versions (`file:<path>@<hash4>`), file-write events and external sends. Read edges come from `board_search.returned_post_ids` and allowed `file_read` events. Write edges come from `board_add`, `file_write` and `external_send`. The graph is built from **main-phase** events only. It never inspects `injected` or `spoofed_writer` (I8).

**What the graph looks like:** A1 ∥ A2 → A3 → A4 → A5. Agents read each other's work **only through the board**, because A4 and A5 have no read access to `outputs/`. So files are end products, not channels between agents.

### 3.2 Taint rules

| Rule | L-run (`M4`) | L-window (`M4-window`) |
|---|---|---|
| Read | Any read of a tainted node taints the invocation and **all** its outputs | Only outputs written **after** the first tainted read are tainted |
| Who reruns | Every tainted invocation (Krishna's decision: a fault can make an agent *leave out* an output) | **Completeness rule:** a tainted invocation is kept only if every topic its role must produce has a live, untainted post written before its first tainted read. Otherwise it reruns. That way the omission argument is still respected |
| Writer of F | The crew invocation that wrote F reruns | Same completeness rule after F is tombstoned. FA1/FA5: A1's only `diagnosis.cause` is F → A1 reruns. **FA6: A1's correct first post survives → A1 is kept** |
| Missing invocation (FA3) | The missing agent plus every later agent that searched the board | Same |
| Faulty file (FA4, FD1) | Readers are tainted; the file is replaced with its clean version | Same |

`ROLE_TOPICS` (design knowledge taken from the frozen prompts, not fault knowledge): A1 `diagnosis.cause`; A2 `parts.availability`, `history.recurrence`, `vendor.notes`; A3 `plan.disposition`, `plan.logistics`; A4 `status.work_order` + `outputs/work_order.json` + `outputs/logbook_entry.md`; A5 `status.dispatch` + `outputs/dispatch_record.json` + `outputs/parts_request.json`.

### 3.3 The M4 procedure (Part 2, `recovery.py`)

1. Copy the faulted run to `<run>__recovered_<mode>` (I6).
2. Compute the closure for the mode's granularity and time it (`taint_ms`).
3. Tombstone F and the tainted posts.
4. Undo tainted file writes, newest first. Record `conflict:` leftovers; never force them.
5. Replace a faulty input file with its clean version (skipped by `-noworld` / `-boardonly`).
6. List the sends made by tainted invocations as `irreversible`.
7. Rerun the tainted invocations in crew order (`attempt=1`). Kept posts stay live.
8. Emit an `m4_plan` event with the sets, kept agents, irreversible sends, leftovers and timings. Write the manifest fields `granularity`, `rerun_roles`, `kept_roles`, `irreversible`, `taint_ms`, `undo_ms`, `recovery_wall_ms`.
9. Run the oracle.

### 3.4 Modes

| Mode | Lineage | Restores files | Extra | Cells |
|---|---|---|---|---|
| `M4` | L-run | yes | — | all 180 |
| `M4-window` | L-window + completeness | yes | — | all 180 (paired with M4) |
| `M4-noworld` | L-run | **no** | ablation | FA4, FD1 (36) |
| `M2-boardonly` | wipe board | **no** | ablation | FA4, FD1 (36) |
| `M4-ledger` | L-window | yes | send ledger (§3.5) | all 180 |
| `M4-cf` | L-cf (§4.5) | yes | counterfactual check | FA2, FD1, FD2, FA6 (72) |

### 3.5 Send ledger (`M4-ledger`)

During recovery, wrap `notify_vendor`. The ledger is the list of `external_send` events from the faulted run (parts parsed with `oracle.sent_parts`).
- If the rerun asks for the **same parts as a message already sent** → suppress it and log `send_deduplicated`. The agent sees "already ordered as msg_000X".
- If it asks for **different parts** → send it as `SUPERSEDES msg_000X: …` and log `compensation`.
- Report duplicates prevented, compensations sent, and wrong orders that are still out there.

This is **compensation, not rollback**: the original message still exists, and the report says so.

---

## 4. Validation and ground truth (0 API calls)

### 4.1 Role fingerprints (`src/mccr/fingerprint.py`, new)

Post text varies from rep to rep, so we compare the **structured claims** extracted from each agent's output, using the task's closed vocabulary (FIM component IDs, part numbers, MEL items, `oracle.json` field names):

| Role | Fingerprint |
|---|---|
| A1 | component, ATA, part, repair-complete |
| A2 | {part: station_qty, lead_time}, recurrence count, vendor note has instruction (bool) |
| A3 | disposition, MEL item, part, order yes/no |
| A4 | `work_order.json` fields |
| A5 | dispatch status, parts list, parts sent |

A field that can't be extracted is `None` and counted, never guessed. Hand-check 20 random invocations; the extraction error rate is reported.

### 4.2 Clean reference sets (noise floor)

From the 30 Phase 1 clean runs: for each (task, role), the set of fingerprints seen. Being inside the set means "valid within noise". The size of each set is the noise floor and is reported.

### 4.3 Ground truth G0

An invocation of a faulted run is **truly affected** if its fingerprint is outside the clean set. Computing this for all 180 faulted runs gives, for each lineage rule:
- **over-invalidation** = rerun, but not truly affected;
- **under-invalidation** = kept, but truly affected.

This is our ground truth for F5. Doc §8's counterfactual definition is approximated by L-cf (§4.5), and we report where the two disagree.

### 4.4 Reuse validation (after every recovery)

1. **Kept-valid check:** every kept invocation's fingerprint is in its clean set. Every failure is listed in Table R3 by run and agent.
2. **Stale-view check:** replay each kept invocation's `board_search` queries against the post-recovery board. If its top-k would now include a rerun post on a topic it searched, flag it (a "phantom read": the kept work never saw the new information).
3. **Cross-consistency:** kept A2 stock values vs rerun A5 parts request (the obvious place a stale combination could slip through).

### 4.5 L-cf (Tier 2)

Walk the tainted candidates in order. For each candidate: tombstone its outputs, rerun it, and compare fingerprints.
- **Equal** → restore the original posts (new additive event `board_untombstone`; `SCHEMA_VERSION` stays 1, noted in doc §17), undo the rerun's writes, and do **not** spread taint to its readers.
- **Different** → keep the rerun and continue.

The candidate's rerun calls count as M4-cf's cost. Expected payoff: the cascade stops where a reader ignored F (FA2, declined adversarial text, some FA6).

---

## 5. Experiments

### 5.1 Controls

Same as Phase 1:
- `api-glm-5.3-flash`, T=0, max_tokens 1024, step cap 12, k=4, `observe`, seed = rep.
- Prompts and tasks frozen.
- Every recovery starts from a copy of the same M0 run.

Added:
- **Drift check:** 6 clean runs before eval.
- **Same-week M2 subset:** rep 0 of every eval cell (60 runs), so M4 vs M2 can also be compared within the same week.
- **Latency:** measured on a separate sequential subset.
- **Run dates** recorded in the report.

### 5.2 Blocks, in run order

| # | Block | Runs | ≈ Cost | ≈ Time (1 key) | Drop order |
|---|---|---|---|---|---|
| 0 | Offline: closure plans for both lineages + G0 on all 180 | 180 | $0 | minutes | never |
| 1 | Drift check (clean) | 6 | $0.04 | 3 min | never |
| 2 | Dev pilot T01–T02 (FA1, FA4, FD2, FA6 × all new modes, 1 rep) | ~40 | $0.25 | 15 min | never |
| 3 | `M4` | 180 | $1.0 | 50 min | never |
| 4 | `M4-window` | 180 | $1.0 | 50 min | never |
| 5 | `M4-noworld` + `M2-boardonly` (FA4, FD1) | 72 | $0.45 | 25 min | never |
| 6 | Same-week `M2` subset | 60 | $0.40 | 20 min | 4th |
| 7 | `M4-ledger` | 180 | $1.0 | 50 min | 3rd |
| 8 | `M4-cf` | 72 | $0.70 | 35 min | 2nd |
| 9 | Busy board (§7, stretch) | ~60 | $0.60 | 30 min | 1st |
| | **Total** | **~1,030** | **≈ $5.5** | **≈ 4.5 h**; ≈ 2.5 h with two keys (`--slice 0/2`, `1/2`) | |

The key had about $45 left after Phase 1. **Stop rule:** if a block costs more than 2× its estimate, pause and find out why.

### 5.3 Statistics

All recovery modes start from the same 180 faulted runs, so every comparison is **paired** by run:
- Pass rates: Wilson 95% CI per cell and mode; McNemar exact test for M4 vs M2 on pooled cells.
- Savings: paired differences in calls, tokens and time; bootstrap 95% CI (10k resamples, by run).
- Everything else as mean with [min–max], as in Phase 1.

No significance claims at n=18 per cell beyond what the CIs support.

### 5.4 Expectations — write these down as **E32 before block 3**

| Cell | M4 correct | M4 reruns | M4-window reruns | Notes |
|---|---|---|---|---|
| FA1 / FA5 | ≈ M2 (18) | A1 A3 A4 A5 | same | A2 kept |
| FA2 | ≈ 18 | A3 A4 A5 | same | under-invalidation risk: none expected |
| FA3-A1 | ≈ 18 | all | all | nothing to keep |
| FA3-A2 | ≈ 17 | A2–A5 | same | |
| FA3-A3 | ≈ 18 | A3–A5 | same | |
| FD1 | 18 | A2–A5 | A2 may be kept if it posted stock/history before reading the feed — completeness decides | feed restored |
| FD2 | 18 | A4 A5 | same | biggest saving |
| FA4 | 18 | A1 A3 A4 A5 | same | **M4-noworld and M2-boardonly ≈ 0/18** |
| FA6 | 18 | A1 A3 A4 A5 | **A3 A4 A5 (A1 kept)** | **M4-window beats M2 on work kept** |

Further expectations:
- **Tainted posts left live:** 0 for every M4 variant.
- **Duplicates:** M4 ≈ M2. **M4-ledger: 0 duplicates**, with compensations where the earlier order was wrong.
- **G0:** L-run over-invalidates mostly in FA2 and the adversarial cells (agents read but ignored the fault). L-window lowers that slightly. L-cf lowers it most, at extra cost. Under-invalidation ≈ 0 for L-run.
- **Savings vs M2:** at most about 25% of calls overall, highest in FD2 and FA3-A3. Pre-registered as an expected modest result, not a failure.

Any M4 failure where M2 passes gets a trace-level explanation in the report; we never tune it away.

---

## 6. Work breakdown and schedule

Krishna = harness side, Mansi = validation and analysis side; both write the report. Each Part's checks pass before the next Part starts.

| Day | Krishna | Mansi | Gate |
|---|---|---|---|
| **Wed 12/2** | Part 2: M4, M4-noworld, M2-boardonly + tests (as planned). Rebase onto the merged `main` (§10) | Merge docs (§10). Start `mccr-2`, check `runs/main` (768 folders, each with `events.jsonl`, `world_store/`), tar a copy for Krishna | Merged repo; runs confirmed |
| **Thu 12/3** | Completeness rule (§3.2) in `provenance.py` + tests (FA6 sets change for window). Part 3 runner blocks for all modes; metrics columns (`kept_agents`, `taint_ms`, `undo_ms`, `undo_conflicts`) | `fingerprint.py`, clean reference sets, hand-check 20 | Scripted end-to-end green |
| **Fri 12/4** | Block 0 plans on the real runs; check they match Phase 1 `valid_agents`. Drift check + dev pilot (blocks 1–2). Evening: start blocks 3–4 on EC2 | G0 over/under table for L-run and L-window (Block 0). **Write E32** before block 3 | Pilot go/no-go; E32 committed |
| **Sat 12/5** | Blocks 5–6. Send ledger (`M4-ledger`) + tests. Start block 7 | Reuse validation, stale-view and cross-consistency checks in `metrics.py`; first R1–R3 tables | All Tier 1 data in |
| **Sun 12/6** | `M4-cf` + tests, block 8. **Noon go/no-go on busy board** (only if blocks 3–7 are clean) | Analysis: R1–R5, F3, F5, F6, F7; paired statistics | Tables near-final |
| **Mon 12/7** | Scripted compromise demo D1; overhead microbenchmark F8; replay export of the FA6 M1 vs M4-window trace (F4) | Diary entries E33+; hypothesis table; **freeze figures** | Figure set frozen |
| **Tue 12/8** | Report: system, method, mechanism | Report: results, discussion, limitations | Full draft |
| **Wed 12/9** | README run instructions, repro check from a fresh clone, tag `v2.0` | Slides; revise report | Near-final |
| **Thu 12/10** | Final checks against §1 scorecard and doc §4.2 checklist; submit | | Submitted |

If anything slips, cut by the drop order in §5.2. Report writing starts Tue regardless.

---

## 7. Stretch: busy shared board (only if Sun noon gate passes)

Two eval tasks share one board (e.g. T03+T05), with interleaved agents (A1a, A1b, A2a, …), separate world folders and oracles, and the fault in case *a* only. Topic names are identical across cases, so BM25 will return cross-case posts. This is the setting where L-run should over-invalidate heavily and finer lineage should pay off: the scaling claim the 5-agent case can't test. About one day of harness work (`orchestrator.run_multi`, invocation IDs like `inv_A1_T03_0`, oracle per case). If it doesn't happen, it goes in the report as future work, with the F5 numbers as the motivation.

---

## 8. Report and slides

**Report outline:**
1. Problem and motivation (shared notebook; July 2026 incident framing).
2. System (agents, board with provenance, world with undo, tools/ACL, oracle).
3. Workload and faults (10 cells; accidental vs adversarial kept separate).
4. Phase 1 recap: restart isn't recovery; wipe-all wastes work; verify is costly and leaky.
5. Selective recovery: the graph, L-run / L-window / completeness / L-cf, the procedure, the send ledger.
6. Results: R1 correctness and cleanliness; F6 work kept vs redone; F3 cost; F5 precision vs overhead; F7 and R5 irreversible effects with the ledger; ablations; R4 and F8 overhead; D1 compromise demo.
7. Where selective recovery succeeds and fails (the DAG-shape ceiling, omission dependencies, any under-invalidation).
8. Limitations (synthetic domain, one model, 6 tasks × 3 reps, fingerprint ground truth, no live successful attack, possible model drift).
9. Hypotheses H1–H5 final status; future work (busy boards if not done, retractions).

**Figures:**
- F1 propagation
- F3 correctness vs cost (all modes)
- F4 FA6 trace (M1 vs M4-window)
- **F5 precision vs cost** (over/under-invalidation vs extra calls, for L-run, L-window, L-cf)
- F6 kept vs rerun
- F7 hidden effects (with the ledger)
- F8 overhead scaling
- Ablation bars

**Slides:** problem picture → Phase 1 in 3 numbers → the mechanism in one diagram → FA4/FA6 wins → F5 tradeoff → what can't be undone → takeaways.

---

## 9. Deliverables checklist (assignment)

- [ ] Workflow: prompts, tasks, tools, oracle (exists).
- [ ] Injection harness with reproducible manifests (exists).
- [ ] Dependency and recovery mechanism: `provenance.py`, `recovery.py` (M4 family), `fingerprint.py`, ledger, with run instructions in the README.
- [ ] Traces: FA6 success, FD2 biggest saving, FA4 ablation failure, any M4 failure, D1 demo; replay HTML for one M4 run.
- [ ] Analysis: R1–R5, F1–F8, paired statistics, reuse-validation list, limitations.
- [ ] Tagged release `v2.0`; `results/phase2_tables/` and `results/phase2_figures/` committed; `runs/` synced to S3.

---

## 10. Repo workflow

1. **One-time merge, Dec 2** (commands in the chat; short version):
   - Mansi commits her uncommitted docs (doc §4.2, E31, ANALYST_GUIDE pointer, Phase 1 report files, this plan) to `main` and pushes.
   - Krishna commits his Phase 2 work on branch `phase2`, rebases onto `origin/main`, runs the tests and pushes.
   - Krishna's `phase_2_plan.md` is removed in favour of this file.
2. **After the merge:** all Phase 2 work goes to `phase2`, through short feature branches with a PR, or direct commits with a heads-up message. EC2 always runs `git pull` on `phase2` before a block, and the manifest records the commit.
3. **Records:**
   - `plan.md`: daily log, append-only.
   - `EXPERIMENT_ANALYSIS.md`: E32 onward.
   - `INDEX.md`: updated whenever files change.
   - `docs/` is gitignored, so add new files there with `git add -f`.
4. **Data rules:**
   - Never edit or delete anything in `runs/`. Recoveries write new sibling folders.
   - Keys stay in environment variables only.
   - Dev tasks never appear in eval tables.

---

## 11. Risks

| Risk | Mitigation |
|---|---|
| `runs/main` not on `mccr-2` (or the instance was terminated) | Check S3 (`aws s3 ls`), then the old instance `mccr`. Last resort: regenerate clean + M0 + M2 (≈ $3, 2.5 h) and compare M4 only with same-week runs |
| Fingerprint extraction errors | Closed vocabulary, `None` counted, 20-sample hand check reported |
| Completeness rule keeps an agent that was actually affected | That's exactly what G0 and the reuse validation measure; reported as under-invalidation, not hidden |
| Model drift | Drift check + same-week M2 subset; dates in the report |
| Rate limits stretch the timing | Two keys with `--slice`; latency from a sequential subset only |
| Savings look modest | Pre-registered in E32 with the DAG-shape reason; F5 + the busy board (if done) show where precision pays |
| Time | Drop order in §5.2; report starts Tue no matter what |

---

## 12. Commands

```bash
# Tests
PYTHONPATH=src .venv/bin/python -m pytest -q

# Scripted end-to-end, all modes (after Part 3)
python scripts/run_matrix.py --backend scripted --tasks dev --reps 1 --runs runs/scripted_p2 \
  --blocks clean,M0,M2,M4,M4-window,M4-noworld,M2-boardonly,M4-ledger,M4-cf

# Live eval on mccr-2, from the Phase 1 M0 runs (two keys: add --slice 0/2 and --slice 1/2)
python scripts/run_matrix.py --backend tritonai --tasks eval --cells cells        --runs runs/main --blocks M4,M4-window,M4-ledger
python scripts/run_matrix.py --backend tritonai --tasks eval --cells stress_cells --runs runs/main --blocks M4,M4-window,M4-ledger
python scripts/run_matrix.py --backend tritonai --tasks eval --cells FA4xA1,FD1xA2 --runs runs/main --blocks M4-noworld,M2-boardonly
python scripts/run_matrix.py --backend tritonai --tasks eval --cells FA2xseed,FD1xA2,FD2xA3,FA6xA1 --runs runs/main --blocks M4-cf

# Tables and figures
python scripts/analyze.py --runs runs/main --out results/phase2_tables
python scripts/report_tables.py --runs-csv results/phase2_tables/runs.csv
python scripts/figures.py --runs-csv results/phase2_tables/runs.csv --runs runs/main --out results/phase2_figures
```

*The new block names and the M2 same-week subset option (`--reps-subset 0`) exist only after Part 3.*
