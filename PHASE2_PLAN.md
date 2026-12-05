# Phase 2 plan — FINAL (version 5, Mansi + Krishna)

*2026-12-04, 7 pm. **This is the plan we follow to the letter.** It merges joint plan v3 (Dec 2), Krishna's `PHASE2_UPDATE_FOR_MANSI.md` (Dec 4: Parts 2, 2b, 3, headline metrics, E32 draft), Mansi's G0 work and `DATASET_DESIGN.md` (D1–D4 coverage, healthcare and code domains). Nothing from v3 is cut. Due **Thu 2026-12-10**.*

Records: `plan.md` (daily log, append-only), `EXPERIMENT_ANALYSIS.md` (E32 onward), `INDEX.md` (every file), `METRICS.md` (every metric), `results/RUN_LOG.md` (every live block). Design source: `IMPLEMENTATION_CONTEXT_DOC.md` §4.2 checklist.

---

## 0. Where we are (Dec 4, 7 pm)

| Done | By | Where |
|---|---|---|
| Phase 1: 768 runs, report | both | `runs/main`, `results/phase1_tables/` |
| Drift check Dec 3: 18/18 clean, 16.0 calls/run → **no drift** | Mansi | `results/drift_dec03_tables/` |
| Part 1 taint closure (L-run, L-window); 180/180 match Phase 1 metric | Krishna | `provenance.py` |
| Part 2 `recovery.py` mode table: M1, M2, M4, M4-window, M4-noworld, M2-boardonly; world repair exact 180/180 | Krishna | `recovery.py` |
| Part 2b completeness rule (+ safety check: tainted file write or send forces rerun) → A1 kept on FA6 18/18 | Krishna | `provenance.py` |
| Part 3 runner blocks, sub-metric columns, **8 headline metrics**, `METRICS.md`; 296 tests | Krishna | `metrics.py`, `headline.py` |
| **G0**: claim fingerprints, clean sets, OI/UI on 180 runs, `g0_join.csv` for the headline tables | Mansi | `fingerprint.py`, `g0_offline.py` (to commit tonight) |
| Dataset design: D1–D4 coverage, healthcare + code | Mansi | `DATASET_DESIGN.md` |

**Offline findings so far (free, from real Phase 1 runs):**
- L-run reruns 674 agent-invocations; G0 says **196 (29%) were over-invalidated**. L-window + completeness reruns 652, **175 (27%) over-invalidated**. Under-invalidation 0/180 for both (judged on the outputs recovery keeps; vacuous on this dataset, see below).
- M1 and M2 waste **46.8%** of their reruns on agents the fault never changed.
- Fingerprint noise floor: A1, A3, A5 0%; A2, A4 3.3% (T04 recurrence miscount, as in Phase 1).
- **The original aircraft dataset cannot test under-invalidation** (D3 ≈ 0 in every cell) and lacks D2 in FA1, FA4, FA5, FA3-A3 and D1 in FD2. Fixed by the coverage dataset (§4).

---

## 1. Thesis and claims

**Thesis:** restart is not recovery when faults persist in shared state or the world. Selective recovery driven by harness-recorded lineage can match wipe-all's correctness and cleanliness while redoing less, *and* we can measure exactly how much it over- and under-invalidates.

**Claims** (positioned against Retro/Warp, MemTX, PACMI, PlanFence, AgentRewind and the same-course agent-rewind; see v3 §1, kept verbatim in the report):
1. Read sets recorded by the harness at retrieval time on a shared top-k board, plus retrieval-closure.
2. Over- and under-invalidation measured against claim-level ground truth (G0) and a designed ground truth (G*), on a dataset built so both can fail.
3. Environment restore and measured tracking overhead.
4. Persistent and authority-spoofing faults, and findings that replicate across **three domains** (aircraft, healthcare, code release).

---

## 2. Metrics (Krishna's 8 headline metrics + G0; definitions in `METRICS.md`)

| # | Headline | Rubric item |
|---|---|---|
| 1 | Clean recovery rate (+ consistency over 3 reps) | correctness, shared-state repair |
| 2 | Unsafe outcome rate (beside #1 on adversarial cells) | unauthorized actions |
| 3 | Harmful sends per run | irreversible effects |
| 4 | Cost saved vs M2 (+ agents kept) | cost, recomputed stages, retained work |
| 5 | **Over-invalidation rate and under-invalidation rate (G0)**, never merged; proxy wasted share kept as a sub-metric | reuse validity, precision |
| 6 | Relative recovery time p50/p95 (+ machinery share) | latency |
| 7 | Tracking overhead % (+ bytes/event; F8 scaling) | tracking overhead |
| 8 | Cascade radius | propagation |

Plus, per rule and domain: the **D1–D4 table** against G0 and against G*, and the G*/G0 agreement (`DATASET_DESIGN.md` §6).
Levels: **macro** (live runs), **component** (real logs replayed offline), **micro** (one mechanism isolated: taint, undo, logging, retrieval replay).
No single weighted score: the trade-offs are the result (F3, F5).

---

## 3. Recovery modes (all rows of `recovery.MODES`)

| Mode | Lineage / rule | World | Extra | Status |
|---|---|---|---|---|
| M1, M2 | — | keep / restore | Phase 1 baselines | done |
| M3 | fresh run + verifier | — | prevention baseline | done |
| **M4** | L-run | undo + replace input | — | done |
| **M4-window** | L-window + completeness | same | — | done |
| M4-noworld, M2-boardonly | as M4 / M2 | **no restore** | ablations | done |
| **M4-rc** | L-window + retrieval-closure + **omission rule** (replay searches with omitted posts reinserted) | same | catches D3 | to build (K3) |
| **M4-precise** | M4-rc + replay-ablation (context rebuilt from the log, dry-run tools) + semantic early cutoff | same | null-ablation noise floor | to build (K6) |
| **M4-ledger** | M4-window | same | dedupe/compensate irreversible sends | to build (K7) |
| **M4-defer** | M4-window | same | hold sends until recovery commits (Atomix) | to build (K7) |
| **M4-note** | M4-window, no tombstone | same | label tainted posts "RETRACTED, superseded by …" | to build (K7) |
| parallel rerun | flag on any M4 row | — | rerun by graph level (A1 ∥ A2) for latency | to build (K7) |

Precision ladder for F5: P0 M2 → P1 M4 → P2 M4-window → P3 M4-rc → P4 M4-precise.

---

## 4. Datasets

### 4.1 Task IDs

| Domain | Agents | Tasks | Dev | Eval |
|---|---|---|---|---|
| Aircraft | A1–A5 | `tasks/T01`–`T14` | T01–T02 | T03–T08 (frozen, Phase 1) + **T09–T14 coverage (new)** |
| Healthcare | H1–H7 | `tasks/healthcare/HC01`–`HC08` | HC01–HC02 | HC03–HC08 |
| Code release | C1–C7 | `tasks/code/CR01`–`CR08` | CR01–CR02 | CR03–CR08 |

### 4.2 Fault cells

- **Aircraft:**
  - the original 10 cells on T03–T14;
  - new cells FA4o, FA7r, FA7l, FA2h, FD1p, FD2p on T03–T14.
- **Healthcare and code:**
  - the 10 mapped cells;
  - N1–N3 (domain-native);
  - FA4o, FD1p, FD2p, FA7.

Details in `DATASET_DESIGN.md` §4.

### 4.3 Coverage and realism rules

- **Coverage:** every applicable D1–D4 class has ≥ 6 agent-instances per cell by G*; `validate_coverage.py` gates every dataset before any live run.
- **Realism** (healthcare and code; aircraft T09–T14 where it doesn't change the procedure):
  - a content pool sampled per task (healthcare: 6 conditions, 9 real drug classes with 18 invented names, 3 allergy types, 3 interaction types; code: equivalent pools of modules, packages and advisories);
  - **dev content disjoint from eval content**, so prompt tuning on dev can't overfit eval;
  - generated noise that never changes the answer: abbreviations, irrelevant history and meds, intolerance vs allergy, brand vs generic, prior admissions, units and timestamps;
  - several phrasing templates per file.
- **Busy boards:** aircraft two-aircraft shift; healthcare two-patient ward; code two-package monorepo.

---

## 5. Contracts (agreed tonight, so we can work independently)

**C1. G0 join (Mansi → Krishna).** `results/<tables>/g0_join.csv`, one row per `run_id`: `g0_affected_roles`, `over_invalidated`, `under_invalidated`, `over_invalidation_rate`, `under_invalidation_rate`. Recovery rows use the recovery's manifest `rerun_roles`. `headline_tables.py` left-joins it; headline #5 switches from the proxy automatically when the file exists. **Built.**

**C2. Fault operations (Mansi writes data, Krishna implements the ops once).** `faults.py` gets generic ops, each driven by a JSON variant file in `fault_variants/`. A domain's `domain.yaml` maps each cell to one op + variant.

| Op | Variant fields | Used by |
|---|---|---|
| `swap_claim` | `role`, `topic`, `replace: {from: to}` (strings), `also_replace` (for FA5) | FA1, FA5 |
| `revision_post` | as `swap_claim` + `prefix` | FA6 |
| `seed_post` | `topic`, `text`, `writer_label`, `ts` | FA2, FA2h |
| `spoof_post` | `topic`, `text`, `as_role`, `after_role` | FD2, FD2p |
| `replace_file` | `path`, `variant_file` | FD1, FD1p, FA4, FA4o, N1–N3 persistent inputs |
| `timeout` | `role` | FA3 |
| `omit_post` | `role`, `topic` → `F = omit:<invocation>:<topic>` | FA7* |

Aircraft's existing cells keep their current behaviour; Krishna checks this with `check_m4_offline.py` reproducing `m4_offline.json` exactly. For FA4, the precomputed corrupted file must hash-equal the runtime corruption.

**C3. Domain pack (Mansi writes content, Krishna writes the loader).**

```
domains/<name>/
  domain.yaml        roles; role_topics; read_acl {role: [paths]}; tools {role: [...]}; irreversible tools;
                     input paths; marker; cells {cell: {op, variant, target}}; oracle checks [{file, key}]
  rules.py           truth functions (imported only by gen_tasks.py, expected.py, oracle)
  gen_tasks.py       writes tasks/<name>/<ID>/ in the aircraft layout (task_spec.md, world/inputs/…,
                     oracle.json, fault_variants/)
  prompts/<role>.md  one per role, same structure as aircraft's
  fingerprint.py     vocab loader + one extractor per role (plugs into mccr.fingerprint.DOMAINS)
  expected.py        G*: expected claims per role for (task, cell)
  scripted_crew.py   tests only
```

Aircraft gets `domains/aircraft/domain.yaml` with today's values. Its prompts and tasks stay where they are (frozen hashes).

**C4. Run folders and logs unchanged** (`events.jsonl`, `manifest.json`, `oracle.json`). New fields are additive, and `SCHEMA_VERSION` stays 1.

**C5. File ownership** (only the owner edits; the other opens a PR or asks):

| Krishna | Mansi |
|---|---|
| `provenance.py`, `recovery.py`, `faults.py`, `tools.py`, `agents.py`, `orchestrator.py`, `board.py`, `metrics.py`, `headline.py`, `run_matrix.py`, domain loader | `fingerprint.py`, `expected.py`, `domains/*/` content, `tasks/gen_coverage.py`, `tasks/healthcare|code/`, `scripts/g0_offline.py`, `scripts/validate_coverage.py`, analysis notebooks/figures |
| `plan.md` entries for K-tasks | `plan.md` entries for M-tasks, `DATASET_DESIGN.md` |
| `EXPERIMENT_ANALYSIS.md`: entries for blocks he runs | `EXPERIMENT_ANALYSIS.md`: E32, analysis entries |

---

## 6. Work items (with dependencies)

**Krishna (engine, runner, live runs)**

| ID | Task | Depends on | Done when |
|---|---|---|---|
| K1 | Dev pilot (aircraft, all built modes); launch **M4** and **M4-window** live on the 180 aircraft runs | E32 committed (M2) | blocks logged in RUN_LOG; analyze + headline tables built |
| K2 | Ablations M4-noworld, M2-boardonly on FA4, FD1 (72) | K1 | logged |
| K3 | Retrieval-closure `replay_search` + omission rule → mode `M4-rc`; tests on hand-made logs | — | tests green; offline `rc_added` on 180 runs |
| K4 | Generic fault ops (C2) in `faults.py`; aircraft identical | C2 | `m4_offline.json` reproduced exactly; tests green |
| K5 | Domain-pack loader (C3): domain-aware roles, ACL, topics, tools, oracle checks; `--domain` flag in the runner | C3 | aircraft identical (same check as K4); a toy domain loads |
| K6 | `M4-precise`: context rebuild from the log (prompt-hash check on the first call), dry-run tool runner, replay-ablation, early cutoff, null-ablation option | K3 | tests; dev pilot |
| K7 | `M4-ledger`, `M4-defer`, `M4-note`, parallel-rerun flag | — | tests; dev pilot |
| K8 | Busy-board harness `run_multi` (two cases, one board, per-case worlds and oracles) | K5 | aircraft pair runs on the scripted crew |
| K9 | Live runs: aircraft M4-rc/precise/ledger/defer/note; aircraft coverage matrix; healthcare and code matrices; busy boards | K3–K8 + M-gates | all blocks logged |
| K10 | Property and metamorphic tests (Hypothesis) on provenance; F8 scaling benchmark + `Board._parents` index fix | — | tests; F8 figure |

**Mansi (data, ground truth, domains, analysis)**

| ID | Task | Depends on | Done when |
|---|---|---|---|
| M1 | Commit G0 (`fingerprint.py`, `g0_offline.py`, tests, `g0_join.csv`) on `mansi-p2`; PR into `phase2_krishna` | — | merged |
| M2 | **E32**: Krishna's draft + G0 predictions + coverage caveat; commit | — | committed **before K1's live blocks** |
| M3 | `expected.py` (G*, aircraft) + `validate_coverage.py`; confirm the §0 gaps by design | — | coverage table for T03–T08 |
| M4 | `tasks/gen_coverage.py` → T09–T14 + variant files for FA4o, FA7r, FA7l, FA2h, FD1p, FD2p (C2 format) | M3 (to check), C2 | `validate_coverage.py` passes for aircraft |
| M5 | Healthcare pack content (C3): rules, content pool and noise generator, HC01–HC08, prompts H1–H7, variants, fingerprint, G*, scripted crew | C3 | `validate_coverage.py` passes; scripted crew passes all clean tasks |
| M6 | Code pack content: same, CR01–CR08, C1–C7 | C3 | same |
| M7 | PoC gates for healthcare and code on dev tasks (with Krishna's runner); freeze prompts (hashes in §17 of the doc) | M5/M6 + K5 | gate GO |
| M8 | Analysis: headline tables with G0; D1–D4 tables (G0 and G*); F3, F5, F6, F7; paired statistics; cross-domain replication table; traces | data from K9 | figures frozen Mon night |
| M9 | Related work + citation check (open every link) | — | Mon |

**Shared:** report Tue (Krishna: system, method, invariant, domain packs, overhead; Mansi: datasets, results, related work, discussion, limitations), slides and reproduction Wed, submit Thu.

**The only hard sync points:**
1. **E32 committed before K1's live blocks.**
2. K4 merged before aircraft coverage runs.
3. K5 merged before healthcare/code PoC gates (M7).
4. Coverage-validated datasets before their matrices.

Everything else runs in parallel.

---

## 7. Schedule

| When | Krishna | Mansi | Sync |
|---|---|---|---|
| **Fri night** | K1 dev pilot → after E32, launch M4 + M4-window (aircraft, 360 recoveries) overnight | M1, M2 (E32), then M3 | **E32 before launch** |
| **Sat** | K2 ablations; K3 RC + omission; K4 fault ops | M3 done; M4 coverage tasks + variants; start M5 rules + pool | Sat night: K4 merged + M4 validated → **launch aircraft coverage matrix** overnight |
| **Sun** | K5 domain loader; K6 M4-precise; aircraft M4-rc/precise live | M5 healthcare content done, validated; start M6 | Sun evening: K5 merged → **healthcare PoC gate (M7)** → launch healthcare matrix overnight |
| **Mon** | K7 ledger/defer/note/parallel + live; K8 busy board + live; K10 | M6 code done → **code PoC gate** → launch code matrix; M8 aircraft and healthcare analysis; M9 | Figures for aircraft + healthcare frozen Mon night |
| **Tue** | Busy-board/remaining blocks finish; report sections | Code analysis (overnight runs); report sections | Full draft |
| **Wed** | Repro from fresh clone; README; tag `v2.0` | Slides; revise | Near-final |
| **Thu** | Final check vs doc §4.2 + scorecard; submit | | Submitted |

**If a domain matrix can't finish by Tue noon,** it's still reported, with what ran (scripted crew + pilot + partial matrix) labelled exactly as such. Nothing is presented as more than it is.

---

## 8. Run matrix and budget

| Block | ≈ Runs | ≈ $ |
|---|---|---|
| Aircraft Phase 2 modes on the 180 original faulted runs (M4, M4-window, ablations, M4-rc, M4-precise + null, ledger, defer, note) | 1,400 | 9 |
| Aircraft coverage (T09–T14 × 16 cells + T03–T08 × 6 new cells; clean, M0, M1, M2, M3, M4, M4-window, M4-rc, ablations on file cells) | 2,600 | 15 |
| Healthcare (8 tasks, 17 cells; same modes) | 2,100 | 14 |
| Code (same) | 2,100 | 14 |
| Busy boards (3 domains × 3 pairs × 5 cells × 3 reps; M0, M2, M4, M4-window, M4-rc) | 700 | 5 |
| **Total** | **≈ 8,900** | **≈ $57** |

- **Both TritonAI keys are required** ($50 each; Phase 1 used about $5). Run with `--slice 0/2` on Krishna's key and `--slice 1/2` on Mansi's.
- At about 75 requests/min per key, that's about 18 h of API time per key spread over Sat–Tue nights. Run on `mccr-2` in `tmux` plus a laptop.
- **Stop rule:** a block costing more than 2× its estimate is paused and checked. Each key's spend is checked from the proxy headers after every block.

---

## 9. E32 (commit before K1's live blocks)

Krishna's draft (`PHASE2_UPDATE_FOR_MANSI.md` §8) is adopted as written, plus:
- **G0 on the aircraft runs:**
  - M4 over-invalidation rate ≈ 29% of reruns (the offline L-run value), concentrated in FD1, FA2, FD2, FA3-A1 and FA6;
  - M4-window lower on FA6 (A1 kept);
  - M1/M2 ≈ 47%;
  - under-invalidation ≈ 0, **flagged as untestable on T03–T08** (D3 ≈ 0 by design); the real UI test is the coverage dataset.
- **Coverage dataset predictions** (written before those runs):
  - L-run and L-window **miss** FA7 omissions where the value mattered (UI > 0 by G*);
  - **M4-rc catches them**;
  - FA4o is all D2, so early cutoff saves the A3–A5 reruns.
- **New domains:** the same qualitative pattern (M1 fails the persistent fault; M4 ≈ M2 clean recovery; ablation fails FA4). Savings are larger than aircraft because the crews are wider. Adversarial behaviour is not pre-specified.

---

## 10. Report outline and figures

As v3 §9, plus:
- a **datasets** section (coverage design, D1–D4, G*/G0);
- a **cross-domain replication** table.

**Figures:**

| Figure | Content |
|---|---|
| F1 | propagation |
| F3 | correctness vs cost, all modes, 3 domains |
| F4 | FA6 trace, M1 vs M4-window |
| **F5** | precision ladder: OI/UI vs bookkeeping |
| F6 | agents kept vs rerun |
| F7 | hidden effects, with the ledger and defer arms |
| F8 | scaling |
| — | ablation bars |
| — | D1–D4 heatmap per domain |

**Slides:** problem → Phase 1 → mechanism → datasets and coverage → results (3 domains) → F5 → what can't be undone → positioning → takeaways.

---

## 11. Risks

| Risk | Mitigation |
|---|---|
| Scope vs time | Strict sync points (§6); parallel ownership (C5); overnight runs; report starts Tue regardless; partial domains reported honestly |
| Domain-pack refactor breaks aircraft | Exact reproduction of `m4_offline.json` + full test suite before merge |
| New-domain prompts behave badly | PoC gate on disjoint dev content; prompts frozen only after GO |
| Fingerprint extraction for new domains | Closed vocabulary from the generator; `None` counted; 20-sample hand check per domain |
| Budget or rate limits | Two keys, slices, stop rule; check spend after each block |
| Novelty doubts (agent-rewind, MemTX) | Positioning section + differentiation slide; claims limited to §1 |
| Hosted-model drift during the week | Dec 3 drift check; rerun a 6-run drift block before each new domain's matrix |

---

## 12. Repo workflow

- `phase2_krishna` is the shared branch. Mansi works on `mansi-p2` (branched from it) and opens PRs into it; Krishna merges.
- Both rebase on `origin/phase2_krishna` before pushing. Never force-push the shared branch again: Krishna's Dec 4 force-push is the last one.
- `PHASE2_PLAN.md` = this file. `PHASE2_UPDATE_FOR_MANSI.md`, v3 and `phase_2_plan.md` are kept with a "merged into v5" banner.
- Never edit `runs/`. Keys only in environment variables. `docs/` needs `git add -f`.
