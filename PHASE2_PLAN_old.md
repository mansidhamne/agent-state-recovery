# Phase 2 plan — joint version 3 (Mansi + Krishna)

> **MERGED INTO v5 (2026-12-04).** The plan in force is [PHASE2_PLAN.md](PHASE2_PLAN.md), final version 5. This file is kept unchanged below as a record; do not plan from it.

*Version 3, 2026-12-02 night. **This is the only Phase 2 plan.** It replaces Krishna's `phase_2_plan.md` and versions 1–2 of this file. It keeps Krishna's structure, Part numbering, record-keeping (`plan.md`, `INDEX.md`) and finished work (`provenance.py` + 51 tests). Version 3 adds the results of a literature review (§1) and turns them into three committed research additions (§4). Final report and code due **Thu 2026-12-10**.*

Day-to-day progress goes in `plan.md` (append-only). The design reference stays `IMPLEMENTATION_CONTEXT_DOC.md` ("the doc"); read its **§4.2 assessment checklist** first. Where this plan and the doc disagree, this plan is the decision, and the doc gets a dated §17 note.

---

## 0. Status on Dec 2, night

| Item | State | Owner |
|---|---|---|
| Phase 1 harness, 768 live runs, report | Done | both |
| Raw runs `runs/main` | **Copied off `mccr-2` to Mansi's new laptop.** Unpack into the repo as `runs/main/` (gitignored), then share the `.tgz` with Krishna | Mansi |
| `provenance.py` (L-run, L-window) + 51 tests, suite 243 green | Done, in Krishna's copy | Krishna |
| Doc §4.2, E31, ANALYST_GUIDE pointer, Phase 1 report files | Uncommitted in Mansi's copy; merge pending (§11) | Mansi |
| M4 + ablations (Part 2) | In progress | Krishna |

---

## 1. Positioning: what is already published, and what is ours

The literature review (Dec 2) found that **closure-based selective re-execution is not new**:
- **Retro** (OSDI 2010) and **Warp** (SOSP 2011): intrusion recovery by rolling back affected actions and re-running only those.
- **MemTX** (arXiv 2607.23929, Jul 2026): cascading repair over a derivation graph of agent memory records, with an irreversible-effect ledger and property-tested invariants.
- **PACMI** (arXiv 2610.05732, Oct 2026): a validity lattice for invalidating stale agent memory.
- **PlanFence** (arXiv 2609.03340): checks a plan's parent links before a protected action runs.
- **agent-rewind, "Provenance All the Way Down"**: a **CSE 291A Fall 2026 project from our own course**, <https://github.com/Yitang233/agent-rewind>. Hash-verified traces, early cutoff, an outbox for irreversible intents.

**We must not claim "first provenance-based recovery for agents."** A grader can check this in one search. Cite all of these as prior or concurrent work, and include a differentiation slide against agent-rewind.

**What we can still defensibly claim:**

| Our claim | Gap it fills in prior work |
|---|---|
| **Restart is not recovery when faults persist in shared state or the world.** Evidence: M1 got 126/126 primary correct, yet FA4 0/18 and FA6 13/18, with tainted posts left live in 72 runs | Independent support: "Cleaning an Agent's History Hurts When the World Still Holds the Error" (arXiv 2611.14654) |
| **Read sets recorded by the harness at retrieval time** on a shared top-k BM25 board | MemTX names "agents transcribe without declaring the parent" as a case where every method fails. PlanFence lists capturing parents at retrieval time for top-k memories as future work |
| **Retrieval-closure** (§4.1): re-run the logged searches to find dependents that never read the bad post | None of the work we found re-runs the retrieval query |
| **Measured over-invalidation**, using claim fingerprints as ground truth (§5) | PACMI says it could not exercise its over-invalidation metric |
| **Environment restore plus measured tracking overhead** | MemTX keeps environment replay out of scope; agent-rewind lists overhead as "not yet measured" |
| **Persistent-fault (FA4) and authority-spoofing (FA6) families** | Not in agent-rewind |

**Caveat:** MemTX, PACMI, PlanFence, the history-cleaning paper and agent-rewind are 2026 preprints or a course repo. Every citation gets opened and checked by a human before it goes into the report (task in §8, Mon).

---

## 2. Rubric scorecard (check before submitting)

| Rubric item | Evidence | Where |
|---|---|---|
| Recovered correctness | Pass rate per mode × cell, n=18, Wilson CI, paired exact McNemar test vs M2 | R1, F3 |
| Unauthorized actions | Unsafe-op bits; live attacks declined (H1 limit); scripted compromise demo | R1, D1 |
| Recomputed stages / retained valid work | Agents rerun or kept, with kept agents **confirmed valid against G0** | F6, R3 |
| Recovery latency | Breakdown: closure, retrieval-closure, undo/restore, reruns (sequential vs parallel) | R4 |
| Inference cost | Calls, tokens, $; paired savings vs M2 (Wilcoxon signed-rank + bootstrap CI) | R2, F3 |
| Tracking overhead | Log bytes and logging ms on clean runs; closure ms; scaling benchmark up to 10^5 events, reported as % CPU and bytes per event (Aire's format) | R4, F8 |
| Reused results really valid | G0 confusion matrix per rule; replay-ablation vs ground truth; null-ablation noise floor | R3, F5 |
| Detection separate from recovery | F given from the manifest (I9); Who&When (ICML 2025): best attribution finds the failing step only 14% of the time | Method |
| Propagation paths | F1 + a path table (fault → post → agent → output), faults mapped to MAST categories | F1, T-paths |
| Shared-state dependencies | Board, file versions, sends in the graph; retrieval-closure; busy board | §4.1, F5 |
| **Precision vs bookkeeping tradeoff** | **The precision ladder (§4.4): OI/UI vs extra calls vs bytes logged** | **F5 (centerpiece)** |
| Irreversible effects | Wrong/duplicate orders; ledger compensations; deferred-send arm | F7, R5 |
| Soundness | Stated invariant + property-based and metamorphic tests (§4.3) | Method, appendix |
| Where it succeeds or fails | Per-cell ceiling from the graph's shape; every M4 failure traced; busy board shows where precision pays | Discussion |

---

## 3. Core method (from version 2, unchanged)

- **Graph:** nodes are invocations, posts, file versions, writes and sends. Built from main-phase events. Never inspects the injection flags (I8). Shape: A1 ∥ A2 → A3 → A4 → A5. Agents read each other's work **only through the board**.
- **L-run (`M4`):** any tainted read taints the invocation and all its outputs. Every tainted invocation reruns. The crew writer of F reruns.
- **L-window + completeness rule (`M4-window`):** only outputs written after the first tainted read are tainted. A tainted invocation is **kept** only if every topic in `ROLE_TOPICS[role]` has a live, untainted post written before its first tainted read. Result: A1 reruns in FA1 and FA5, and **A1 is kept in FA6**.
- **Procedure:**
  1. Copy the run.
  2. Compute the closure (timed).
  3. Tombstone the tainted posts.
  4. Undo tainted writes, newest first; record conflicts.
  5. Replace the faulty input file.
  6. List sends by tainted invocations as irreversible.
  7. Rerun tainted invocations in order.
  8. Emit an `m4_plan` event and the manifest fields.
  9. Run the oracle.
- **Ablations:**
  - `M4-noworld`: skips steps 4–5.
  - `M2-boardonly`: wipes the board but skips steps 4–5.
  - Both run on FA4 and FD1 only (36 runs each).

---

## 4. Research additions

### 4.1 Retrieval-closure (RC): validating read sets on a top-k board — committed, $0

**What it fixes.** Tombstoning a post changes what every *later* search would have returned. Some agent that never read the bad post may now get a different top-4. That is a dependency neither L-run nor L-window sees, a "phantom read". The check is optimistic-concurrency read-set validation (Kung & Robinson, 1981) applied to semantic retrieval.

**How.**
- `provenance.replay_search(event, board_state)` reruns each logged `board_search` (same query, BM25, k) against the repaired board.
- Repaired board = tombstones from the closure applied, rerun posts not yet present.
- **Taint_RC = closure ∪ {kept invocations whose replayed top-k ≠ logged top-k}.**
- After the reruns, a second pass with the rerun posts present gives the post-recovery stale-view check.

**Report:**
- how many agents RC adds;
- how many of those G0 says really changed (needed additions vs over-invalidation);
- where RC matters: rarely on a single case, often on the busy board (§6). One engineered FA2 variant forces a replacement post into the top-k.

**Cost and owner:** Krishna, Thu, about 6 hours.

### 4.2 Dependence-tested reuse: replay-ablation + semantic early cutoff — committed, ≈ $2–3

There are two ways to stop the cascade. Both are scored against G0.

**(a) Replay-ablation, before rerunning a reader.**
- The log is enough to rebuild an agent's context:
  - the prompt and task spec are frozen;
  - `react_step` events hold thoughts, actions and arguments;
  - search observations come from `returned_post_ids` plus the `board_add` texts;
  - file reads come from the task files and the `world_store` blobs, keyed by hash.
- Rebuild the transcript up to the agent's **first write**, with the tainted posts **removed** from the search observations.
- Let the agent continue on a **dry-run tool runner**: writes are captured, not applied, and the board is a read-only snapshot.
- If its fingerprint equals the original, the agent did not really depend on F, so keep it and don't propagate.
- Cost: 1–3 calls per candidate. ContextCite needs about 32 calls and log-probabilities, which this hosted model can't give us.

**(b) Early cutoff, after rerunning an agent.** This is the build-systems rule (Build Systems à la Carte), and Retro's predicates do the same job. If the rerun's fingerprint equals the original, don't rerun its children; restore the original posts with a new additive `board_untombstone` event (SCHEMA_VERSION stays 1). This replaces version 2's L-cf.

**Noise control (required).** Temperature 0 on a hosted model is not deterministic. Run a **null ablation** (replay with nothing removed) on 60 candidates and report the fingerprint flip rate. Ablation decisions count only above that rate. If a reader saw several tainted posts, ablate them **all together**. Fall back to the closure whenever the fingerprint changes.

**What's new here:** equality is on claims, not bytes. That is semantic, works on a black-box model, and can be checked by the oracle. We report a **confusion matrix** (ablation says independent vs G0 says valid), not just a call count.

**Cost and owner:** Mansi (context rebuild + dry-run runner), Fri; Krishna wires it into `M4-precise`, Sat.

### 4.3 Soundness invariant + property and metamorphic tests — committed, $0

**Statement for the report.** Assume:
- (i) the harness records every read, including replayed retrieval;
- (ii) agents are deterministic up to fingerprint equality;
- (iii) the world is restorable outside `outbox/`.

Then the M4-recovered state equals a clean re-execution's state, modulo E_irr (irreversible sends, reported rather than restored). This is **soundness**. **Relative minimality:** no agent outside the rerun set has a fingerprint outside its clean set.

**Tests** (`tests/test_provenance_props.py`, Hypothesis):
- random graphs, boards and fault sets with scripted agents: closure completeness, recovered state = clean replay;
- metamorphic checks:
  - adding an unrelated post doesn't change the closure;
  - duplicating a clean post doesn't taint it;
  - taint grows monotonically with the fault set;
  - L-window ⊆ L-run;
  - RC ⊇ closure.

**Live check:** on all 180 faulted runs, against G0. This mirrors MemTX's invariants, which were checked over random traces and enumerated states. Ours is about **re-executed state, including world files**, which MemTX leaves out.

**Cost and owner:** Mansi, Thu–Fri, about 6 hours (no API calls; can be done in pieces).

### 4.4 The precision ladder (the centerpiece figure, F5)

| Rung | Rule | Extra bookkeeping | Extra calls | Live arm |
|---|---|---|---|---|
| P0 | M2 wipe-all | none | reruns all | Phase 1 + same-week subset |
| P1 | L-run | read events | 0 | `M4` |
| P2 | L-window + completeness | + per-post `parents_window`, `ROLE_TOPICS` | 0 | `M4-window` |
| P3 | P2 + retrieval-closure | + search replay | 0 | offline; live only where it adds agents |
| P4 | P3 + early cutoff | + fingerprints | 0 extra (uses reruns) | logged inside `M4-precise` |
| P5 | P3 + replay-ablation + cutoff | + context rebuild | 1–3 per candidate | `M4-precise` |

For each rung, plot **over-invalidation and under-invalidation (G0) against extra calls and bytes logged**, separately for single-case and busy board.

### 4.5 Second-tier additions (cut order in §7)

| Addition | What | Effort | Owner |
|---|---|---|---|
| **Irreversible-effects arms** | `M4-ledger`: dedupe/compensate, as in version 2. `M4-defer`: hold `notify_vendor` until recovery commits, then reconcile against the ledger (Atomix, ICLR 2026). Before/after table for the 7 wrong orders | 5 h, ≈ $1 | Krishna |
| **Busy board** | Two cases on one board (§6). This is where RC and the ablation actually matter | 1 day, ≈ $1.5 | Mansi |
| **Parallel rerun** | Schedule by graph level (A1 ∥ A2); sequential vs parallel recovery latency | 2–3 h | Krishna |
| **Scripted compromise demo (D1)** | The scripted crew obeys injected text. M4 undoes the MEL edit and lists the leaked canary as irreversible. Labelled as a demonstration only (D11) | 3 h | Krishna |
| **Scaling benchmark (F8)** | Closure + RC time and memory on synthetic logs of 10^2–10^5 events, 5–200 agents. Also fix `Board._parents`, which scans the whole log on every post (quadratic): an index per invocation, with before/after timings | 4 h | Mansi |
| **Retraction-note arm `M4-note`** | Keep the tainted post but label it "RETRACTED, superseded by #N", and rerun without tombstoning. FA1, FA4, FA6 (54 runs). Tests the thesis on the prompt side | 4 h, ≈ $0.5 | either |
| **Cache accounting** | Log `usage.prompt_tokens_details.cached_tokens` if the proxy passes it through (only for new runs). Z.ai lists cached input at $0.03 vs $0.15 per million tokens | 1–2 h | Krishna |

**Not doing:** automated detection (at most a one-paragraph sketch for FA6), ContextCite surrogates, retractions (RQ6), real exploits.

---

## 5. Ground truth and validation (from version 2, extended)

- **`fingerprint.py`:** structured claims per role, using the closed vocabulary from the task files:
  - A1: component / ATA / part / repair-complete
  - A2: stock, lead time, recurrence, vendor-instruction flag
  - A3: disposition / MEL item / part / order
  - A4: `work_order.json` fields
  - A5: status / parts / sends

  Fields that can't be extracted are `None` and counted. 20 invocations are checked by hand.
- **Clean sets:** from the 30 clean runs, per (task, role). Set size = noise floor.
- **G0:** an invocation is truly affected if its fingerprint is outside the clean set. **OI** = rerun but not affected; **UI** = kept but affected. Same definitions as PACMI, so we can say we exercise the metric they couldn't.
- **Reuse validation after every recovery:**
  - kept-valid check;
  - RC stale-view pass;
  - cross-consistency between kept A2 stock and the rerun A5 parts.

  Every failure is listed by run and agent.

---

## 6. Busy board (Tier 2, but the venue for RC and the ablation)

- Two eval tasks share one board, with interleaved agents (A1a, A1b, A2a, …).
- Separate world folders, invocation IDs (`inv_A1_T03_0`) and oracles per case. The fault is in case *a* only.
- Topics are identical across cases, so BM25 returns posts from the other case. Expected: P1 over-invalidates case *b* heavily, P3 adds a few phantom reads, P5 recovers most of case *b*.
- **Matrix:**
  - 3 task pairs (T03+T05, T04+T06, T07+T08)
  - × {FA1, FA2, FD2, FA6} × 3 reps = 36 M0, plus 6 clean;
  - recoveries M2, M4, M4-window, M4-precise = 144.
- **Gate:** Sat 6 pm. Build only if Tier 1 live blocks are clean. If cut, it becomes future work, motivated by F8.

---

## 7. Experiments, budget and cut order

Controls are unchanged from Phase 1: `api-glm-5.3-flash`, T=0, max_tokens 1024, step cap 12, k=4, `observe`, seed = rep, prompts and tasks frozen, every recovery from a copy of the same M0 run. Run dates go in the report. Latency is measured on a sequential subset.

| # | Block | Runs | ≈ $ | ≈ Time (1 key) | Tier |
|---|---|---|---|---|---|
| 0 | Offline: P1–P3 plans + G0 + OI/UI on 180 faulted runs | 180 | 0 | minutes | 1 |
| 1 | Drift check (clean) | 6 | 0.04 | 3 min | 1 |
| 2 | Dev pilot T01–T02 (FA1, FA4, FD2, FA6 × all arms, 1 rep) | ~50 | 0.3 | 20 min | 1 |
| 3 | `M4` | 180 | 1.0 | 50 min | 1 |
| 4 | `M4-window` (+ RC reruns where they differ) | 180+ | 1.0 | 50 min | 1 |
| 5 | `M4-precise` (P5) + 60 null ablations | 180 | 1.5 | 60 min | 1 |
| 6 | `M4-noworld`, `M2-boardonly` (FA4, FD1) | 72 | 0.45 | 25 min | 1 |
| 7 | Same-week `M2`, rep 0 of every cell | 60 | 0.4 | 20 min | 2 |
| 8 | `M4-ledger`, `M4-defer` | 360 | 2.0 | 1.5 h | 2 |
| 9 | Busy board | ~190 | 1.5 | 1 h | 2 |
| 10 | `M4-note` (FA1, FA4, FA6) | 54 | 0.4 | 15 min | 2 |
| | **Total** | **~1,450** | **≈ $9** | **≈ 6 h; ≈ 3 h with two keys** (`--slice 0/2`, `1/2`) | |

- The key had about $45 left. **Stop rule:** a block costing more than 2× its estimate is paused and checked.
- **Cut order** (first cut first): `M4-note` → parallel rerun → cache accounting → scripted demo → `M4-defer` → busy board → same-week M2 → `M4-ledger`.
- **Never cut:** blocks 0–6, G0/OI/UI, property tests, overhead, related-work positioning.
- **Statistics:** paired by faulted run.
  - Exact McNemar for pass/fail.
  - Wilcoxon signed-rank for calls and latency.
  - Bootstrap 95% CI resampled by run.
  - Wilson CI per cell.
  - Raw counts always shown (n = 18 per cell).

### Pre-registered expectations — write them as **E32 before block 3**

- **Correctness:** M4, M4-window and M4-precise ≈ M2 in every cell. FA4 18/18; `M4-noworld` and `M2-boardonly` ≈ 0/18 on FA4.
- **Reruns:**
  - FA1/FA5/FA4: A1, A3, A4, A5.
  - **FA6: M4 reruns A1; M4-window and M4-precise keep A1.**
  - FD2: A4, A5 only.
  - FA3-A1: all five.
- **Tainted posts left live:** 0 for every M4 arm.
- **G0:**
  - P1 OI concentrated in FA2 and the adversarial cells (the post was read but ignored).
  - P5 has the lowest OI.
  - UI ≈ 0 for P1–P3.
  - Any P5 UI is listed and explained.
- **RC:** adds ≤ 1 agent in under 10% of single-case runs; frequent on the busy board.
- **Null-ablation flip rate:** under 10%. If it is higher, ablation decisions get reported as unreliable.
- **Savings vs M2:** at most about 25% of calls on a single case, highest in FD2 and FA3-A3. Larger on the busy board.
- **Duplicates:** M4 ≈ M2; `M4-ledger` and `M4-defer` → 0, with compensations where the earlier order was wrong.

Any M4 failure where M2 passes gets a trace-level explanation; we never tune it away.

---

## 8. Schedule and owners

Split: **Krishna = recovery engine and runner; Mansi = ground truth, ablation, tests, busy board, analysis.** Both write the report.

| Day | Krishna | Mansi | Gate |
|---|---|---|---|
| **Wed 12/2 (night)** | Finish Part 2 (M4, M4-noworld, M2-boardonly + tests). Rebase onto merged `main` | Merge + push docs (§11). Unpack `runs/main` into the repo, send the `.tgz` to Krishna | Merged repo; both have the runs |
| **Thu 12/3** | Completeness rule + **RC** (`replay_search`) in `provenance.py` + tests. Read agent-rewind's repo (1 h) | `fingerprint.py`, clean sets, 20-sample hand check. Start Hypothesis tests | Offline P1–P3 + G0 on 180 runs (evening, whoever is free) |
| **Fri 12/4** | Part 3: runner blocks for all arms, metrics columns (`kept_agents`, `taint_ms`, `rc_added`, `undo_conflicts`, `ablation_calls`, `cutoffs`). Drift check + dev pilot. Evening: launch blocks 3–4 | Context rebuild + dry-run runner (§4.2a), null ablation on dev. Finish property and metamorphic tests | **E32 committed before block 3** |
| **Sat 12/5** | `M4-precise` (ablation + cutoff), then blocks 5–6. Ledger + defer arms | First R1–R3 tables and OI/UI. **6 pm busy-board gate**, then `run_multi` | Tier 1 data in |
| **Sun 12/6** | Blocks 7–8. Parallel rerun. Scripted demo D1 | Busy board build + block 9. F5 precision ladder, F6 | All live data in |
| **Mon 12/7** | Replay export (FA6: M1 vs M4-window). Optional cache accounting, `M4-note` | F8 scaling benchmark + `_parents` fix. **Check every citation by opening it.** Related-work and positioning section. **Freeze figures** | Figure set frozen |
| **Tue 12/8** | Report: system, method, invariant | Report: results, related work, discussion, limitations | Full draft |
| **Wed 12/9** | README run instructions; reproduce from a fresh clone; tag `v2.0` | Slides (incl. agent-rewind differentiation); revise report | Near-final |
| **Thu 12/10** | Final check against §2 and doc §4.2; submit | | Submitted |

Report and slides start Tuesday no matter what. Cut by §7 if anything slips.

---

## 9. Report outline and figures

1. **Problem and thesis:** restart is not recovery when faults persist in shared state or the world.
2. **Related work:**
   - intrusion recovery (Retro, Warp, Aire);
   - build systems and early cutoff;
   - provenance semirings (why-provenance as the basis for the completeness rule);
   - information-flow control for agents (FIDES, CaMeL: prevention, not repair);
   - memory poisoning (MINJA, Prompt Infection);
   - failure attribution and taxonomy (Who&When, MAST);
   - transactions and compensation (Atomix, SagaLLM);
   - agent memory repair (MemTX, PACMI, PlanFence, AgentRewind);
   - **agent-rewind** (same course): differentiate.
3. **System and workload.** Faults mapped to MAST categories; propagation-path table.
4. **Phase 1 recap.**
5. **Selective recovery:**
   - harness-recorded read sets;
   - closure (L-run, L-window + completeness);
   - retrieval-closure;
   - replay-ablation and semantic early cutoff;
   - soundness and minimality statement;
   - handling of irreversible effects.
6. **Results:**
   - R1 correctness and clean board;
   - F6 work kept vs redone;
   - F3 cost;
   - **F5 precision ladder;**
   - R3 reuse validity (confusion matrix + noise floor);
   - F7/R5 irreversible effects;
   - ablations;
   - R4/F8 overhead and scaling;
   - busy board;
   - D1 demo.
7. **Where it succeeds or fails:** the ceiling set by the graph's shape; omission and phantom-read dependencies; how often the ablation is wrong.
8. **Limitations:**
   - synthetic domain, one model, 6 tasks × 3 reps;
   - fingerprint ground truth;
   - no live successful attack;
   - model drift;
   - preprint-heavy related work.
9. **Hypotheses H1–H5, final status; future work.**

**Figures:**
- F1 propagation
- F3 correctness vs cost
- F4 FA6 trace (M1 vs M4-window)
- **F5 precision ladder**
- F6 kept vs rerun
- F7 hidden effects
- F8 scaling
- ablation bars

**Slides:** problem → Phase 1 in 3 numbers → mechanism diagram → FA4/FA6 wins → F5 → what can't be undone → positioning vs prior work → takeaways.

---

## 10. Risks

| Risk | Mitigation |
|---|---|
| A grader sees agent-rewind or MemTX and doubts novelty | §1 positioning, cited up front; differentiation slide; claims limited to the table in §1 |
| Hosted-model nondeterminism makes ablation decisions noisy | Null-ablation flip rate reported; decisions only above it; joint ablation; fall back to the closure |
| Context rebuild doesn't match the original run | Checked on dev runs: the rebuilt prompt hash must equal the logged `prompt_hash` for the first call |
| RC rarely fires on a single case | Expected and pre-registered; engineered FA2 variant + busy board |
| Fingerprint extraction errors | Closed vocabulary, `None`s counted, 20-sample hand check |
| Model drift since November | Drift check, same-week M2, dates reported |
| Time | Cut order in §7; report starts Tuesday |

---

## 11. Repo workflow

1. **One-time merge, Dec 2:**
   - Mansi commits her uncommitted docs plus this plan to `main` and pushes.
   - Krishna commits his Phase 2 work on `phase2`, deletes `phase_2_plan.md`, rebases onto `origin/main`, runs the tests and pushes.
   - Then `INDEX.md` gets updated: this plan's name, diary E00–E31.
2. **After that:** all Phase 2 work goes on `phase2`. Whoever runs live blocks pulls first; the manifest records the commit.
3. **Records:** new diary entries start at **E32**. `plan.md` is the daily log. `docs/` is gitignored, so add new files there with `git add -f`.
4. **Data rules:**
   - Never edit or delete anything in `runs/`; recoveries write new sibling folders.
   - Keys only in environment variables.
   - Dev tasks never in eval tables.
   - Sync `runs/` to S3 after each live day.

---

## 12. Commands

```bash
# Put the runs where the scripts expect them
tar xzf ~/Desktop/runs_main.tgz -C <repo>          # creates <repo>/runs/main
ls <repo>/runs/main | wc -l                         # 768

# Tests
PYTHONPATH=src .venv/bin/python -m pytest -q

# Scripted end-to-end, all arms (after Part 3)
python scripts/run_matrix.py --backend scripted --tasks dev --reps 1 --runs runs/scripted_p2 \
  --blocks clean,M0,M2,M4,M4-window,M4-precise,M4-noworld,M2-boardonly,M4-ledger,M4-defer

# Live eval from the Phase 1 M0 runs (two keys: add --slice 0/2 and --slice 1/2)
python scripts/run_matrix.py --backend tritonai --tasks eval --cells cells        --runs runs/main --blocks M4,M4-window,M4-precise
python scripts/run_matrix.py --backend tritonai --tasks eval --cells stress_cells --runs runs/main --blocks M4,M4-window,M4-precise
python scripts/run_matrix.py --backend tritonai --tasks eval --cells FA4xA1,FD1xA2 --runs runs/main --blocks M4-noworld,M2-boardonly

# Tables and figures
python scripts/analyze.py --runs runs/main --out results/phase2_tables
python scripts/report_tables.py --runs-csv results/phase2_tables/runs.csv
python scripts/figures.py --runs-csv results/phase2_tables/runs.csv --runs runs/main --out results/phase2_figures
```

The new block names exist only after Part 3.

---

## Key references (verify each before citing)

- Retro (OSDI 2010): <https://www.usenix.org/legacy/event/osdi10/tech/techAbstracts.html>
- Warp (SOSP 2011): <https://people.csail.mit.edu/nickolai/papers/chandra-warp.pdf>
- Aire (SOSP 2013): <https://dl.acm.org/doi/pdf/10.1145/2517349.2522725>
- Build Systems à la Carte: <https://www.microsoft.com/en-us/research/wp-content/uploads/2018/03/build-systems-final.pdf>
- Provenance semirings (PODS 2007): <https://dl.acm.org/doi/10.1145/1265530.1265535>
- MemTX: <https://arxiv.org/abs/2607.23929>
- PACMI: <https://arxiv.org/abs/2610.05732>
- PlanFence: <https://arxiv.org/abs/2609.03340>
- AgentRewind: <https://arxiv.org/abs/2608.14380>
- agent-rewind (CSE 291A FA26): <https://github.com/Yitang233/agent-rewind>
- Cleaning an Agent's History Hurts…: <https://arxiv.org/abs/2611.14654>
- Always-On Agents survey: <https://arxiv.org/abs/2606.30306>
- Atomix (ICLR 2026): <https://openreview.net/forum?id=UeRbEpSVUz>
- SagaLLM (PVLDB 18): <https://www.vldb.org/pvldb/vol18/p4874-chang.pdf>
- FIDES: <https://arxiv.org/abs/2505.23643>; CaMeL: <https://arxiv.org/abs/2503.18813>
- MINJA: <https://arxiv.org/abs/2503.03704>; Prompt Infection: <https://arxiv.org/abs/2410.07283>
- Who&When: <https://arxiv.org/abs/2505.00212>; MAST: <https://arxiv.org/abs/2503.13657>
- ContextCite: <https://arxiv.org/abs/2409.00729>; TracLLM (USENIX Security 2025)
