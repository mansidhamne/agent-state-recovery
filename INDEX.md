# INDEX.md — what every file is and which task made it

Paths are relative to the project root. **"Phase 1"** means files that existed before [plan.md](plan.md) started
on 2026-12-01: built Oct 30 – Nov 3 for the Phase 1 report, first committed Nov 3. Task names for newer files match
`plan.md`.

## Planning and documentation

| Path | Description | Created by | Status |
|---|---|---|---|
| [plan.md](plan.md) | Phase 2 planning and progress log, grouped by date to Dec 10 | Part 0 setup (2026-12-01) | current |
| [phase_2_plan.md](phase_2_plan.md) | **Old.** Krishna's self-contained Phase 2 plan: project summary, Phase 1 results, Phase 2 aim and targets, Parts 2–6, experiment design and expectations, schedule to Dec 10, risks, report outline, commands | Full Phase 2 plan document (2026-12-02) | superseded by v3 (2026-12-03), then v5 (2026-12-04); kept as a record |
| [PHASE2_PLAN_old.md](PHASE2_PLAN_old.md) | Joint plan version 3 (2026-12-02), renamed by Krishna when v5 arrived | Mansi; renamed 2026-12-04 | superseded by v5; kept as a record |
| [K9_FOR_MANSI.md](K9_FOR_MANSI.md) | Instructions for Mansi's machine for the K9 live matrix: shares 2/4 and 3/4 of `scripts/k9_chain.sh`, checks, restart rule, what to send back | K9 full live matrix (2026-12-08) | current |
| [PHASE2_UPDATE_FOR_MANSI.md](PHASE2_UPDATE_FOR_MANSI.md) | Krishna's update for Mansi, to merge into PHASE2_PLAN.md: status, decisions that refine v3, findings so far, the eight headline metrics, updated schedule and owners, asks, interfaces, commands, E32 draft | Part 3 metrics and plan update (2026-12-04) | merged into v5; kept as a record |
| [METRICS.md](METRICS.md) | Definitions of every sub-metric column in `runs.csv` and the eight headline metrics; levels (macro/component/micro); conventions | Part 3 metrics (2026-12-04) | current |
| [INDEX.md](INDEX.md) | This catalogue | Part 0 setup (2026-12-01) | current |
| [README.md](README.md) | Project overview and how to run it | Phase 1 | current |
| [IMPLEMENTATION_CONTEXT_DOC.md](IMPLEMENTATION_CONTEXT_DOC.md) | Design source of truth (§0–19): hypotheses, rules, metrics, log schema, Phase 2 spec (§11), decision log (§17). §4.2 (added by Mansi in f9654fb, 2026-12-02) holds the assignment's Phase 2 assessment requirements and checklists: read it before any Phase 2 work | Phase 1 | current |
| [EXPERIMENT_ANALYSIS.md](EXPERIMENT_ANALYSIS.md) | Append-only experiment diary, E00–E33 (E31, added by Mansi in f9654fb: Phase 2 assessment requirements recorded in doc §4.2; E32 Phase 2 pre-registration; E33 live M4 results vs E32) | Phase 1 | current, append only |
| [ANALYST_GUIDE.md](ANALYST_GUIDE.md) | How to read runs, tables and logs; rules for analysis | Phase 1 | current |
| [PHASE1_REPORT.md](PHASE1_REPORT.md) | Phase 1 report in Markdown ("When Restart Is Not Recovery…") | Mansi, Phase 1 report files (committed 2026-12-02, f9654fb) | current |
| [report/final_report.tex](report/final_report.tex), [report/figures/](report/figures/) | **Final report draft** (LaTeX, two-column, Times, 7 in × 9 in block): question, design, datasets, method, aircraft results with G0, retrieval-closure, scaling, related work, lessons, limitations. K9 parts marked `\todo`; preprint citations marked `% VERIFY`. Figures: `fig1_pipeline.{pdf,png}` (new Fig. 1, drawn by `report/make_fig1.py`), `F8_scaling.{pdf,png}` (K10), `F4_example_trace.{pdf,png}` (Phase 1, spare). `report/final_report_overleaf.zip` (gitignored) bundles the .tex and figures for Overleaf: New Project → Upload Project | Final report — first full draft (2026-12-08) | draft |
| [report/make_fig1.py](report/make_fig1.py) | Draws the final report's Fig. 1 (faulted run with taint, harness log, selective-recovery pipeline) at one-column print size with matplotlib. `python report/make_fig1.py` → `report/figures/fig1_pipeline.{pdf,png}` | Final report — first full draft (2026-12-08) | current |
| [phase1_report_fixed.tex](phase1_report_fixed.tex), [phase1_report_fixed.pdf](phase1_report_fixed.pdf) | Phase 1 report, LaTeX source (two-column) and compiled PDF | Mansi, Phase 1 report files (committed 2026-12-02, f9654fb) | current |
| [figures/figure1_architecture.html](figures/figure1_architecture.html), [figures/figure1_architecture.png](figures/figure1_architecture.png) | Report Figure 1, the system architecture diagram (HTML source and PNG) | Mansi, Phase 1 report files (committed 2026-12-02, f9654fb) | current |
| [docs/M4_VALUE.md](docs/M4_VALUE.md) | What M4 must beat M1–M3 on, with Phase 1 numbers | Phase 1 | current |
| [docs/PHASE1_REPORT_SOURCES.md](docs/PHASE1_REPORT_SOURCES.md) | Which file backs each Phase 1 report number | Phase 1 | current |
| [docs/PROJECT_GUIDE.html](docs/PROJECT_GUIDE.html) | Self-contained HTML project guide. Built by `docs/build_guide.py` from `docs/guide_src/` and the markdown docs | Phase 1 | generated output |
| [docs/build_guide.py](docs/build_guide.py) | Builds `PROJECT_GUIDE.html`: `python docs/build_guide.py` | Phase 1 | current |
| [docs/guide_figs.py](docs/guide_figs.py) | Inline SVG diagrams for the guide | Phase 1 | current |
| [docs/guide_src/](docs/guide_src/) | Hand-written HTML/CSS/JS tabs and log summaries for the guide | Phase 1 | current |
| [aws/README.md](aws/README.md) | Runbook for the EC2 instance (`mccr`, later `mccr-2`) | Phase 1 | current |
| [PHASE2_PLAN.md](PHASE2_PLAN.md) | **The Phase 2 plan (final, v5, 2026-12-04)**: status, claims, metrics, modes, datasets, contracts C1–C5, work items K1–K10 / M1–M9, schedule, budget, E32 summary, risks, repo workflow | Mansi, merging v3 + Krishna's update (2026-12-04) | current |
| [DATASET_DESIGN.md](DATASET_DESIGN.md) | Dependence classes D1–D4, why the original dataset can't test under-invalidation, G* vs G0, design levers, aircraft coverage tasks T09–T14 and new cells, healthcare (HC01–HC08) and code (CR01–CR08) domain designs, realism rules | Mansi (2026-12-04) | current |

Note: `.gitignore` ignores `docs/`, so new files there must be added with `git add -f`. Since f9654fb it also ignores `.DS_Store`.

## Configuration and prompts

| Path | Description | Created by | Status |
|---|---|---|---|
| [config/model.yaml](config/model.yaml) | Model id, temperature 0, max_tokens, timeouts | Phase 1 | current |
| [config/phase1.yaml](config/phase1.yaml) | Task splits, fault cells, stress cells, block priority; `coverage_cells` and `coverage_tasks` (T09–T14) for `run_matrix.py --cells coverage_cells` / `--tasks coverage` | Phase 1; coverage lists in K4 (2026-12-05) | current |
| [prompts/](prompts/) | System prompts `A1_fault_analyst.md` … `A5_dispatch_parts.md`, plus `verifier.md` (M3). Frozen after the PoC gate; their hashes are logged per run | Phase 1 | frozen |
| [pyproject.toml](pyproject.toml), [requirements.txt](requirements.txt) | Python 3.12 package and pinned dependencies | Phase 1 | current |

## Library code — `src/mccr/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [src/mccr/schema.py](src/mccr/schema.py) | Record types (AgentCtx, Post, …) and `SCHEMA_VERSION` | Phase 1 | current |
| [src/mccr/logging.py](src/mccr/logging.py) | Append-only JSONL `EventLog` (with a per-invocation index, `events_of`); `read_events` | Phase 1; index K10 (2026-12-08, merged into `phase2_krishna` 2026-12-09 via `g0cols`) | current |
| [src/mccr/board.py](src/mccr/board.py) | Shared board: BM25 search, provenance (`parents_run`/`parents_window`), tombstones, `from_events` rebuild; `_parents` reads the invocation's events only | Phase 1; `_parents` fix K10 (2026-12-08, merged into `phase2_krishna` 2026-12-09 via `g0cols`) | current |
| [src/mccr/world.py](src/mccr/world.py) | Run file tree: snapshot/restore, undo log (`undo_writes`), tree hash; `outbox/` excluded | Phase 1 | current |
| [src/mccr/tools.py](src/mccr/tools.py) | `ToolRunner` (ACL, policy, logging); `VerifiedToolRunner` for M3 | Phase 1 | current |
| [src/mccr/agents.py](src/mccr/agents.py) | ReAct loop for one agent invocation | Phase 1 | current |
| [src/mccr/llm.py](src/mccr/llm.py) | `TritonAIClient` (live) and `ScriptedClient` (tests) | Phase 1 | current |
| [src/mccr/rules.py](src/mccr/rules.py) | True domain rules, hidden from agents | Phase 1 | current |
| [src/mccr/oracle.py](src/mccr/oracle.py) | Grades a run against `tasks/<T>/oracle.json`; wrong-message check | Phase 1 | current |
| [src/mccr/faults.py](src/mccr/faults.py) | Fault cells and the `Injector`. The 10 original aircraft cells use the Phase 1 code; every other cell (6 aircraft coverage cells `COVERAGE_CELLS`, all healthcare and code cells) uses the 7 generic C2 ops (`swap_claim`, `revision_post`, `seed_post`, `spoof_post`, `replace_file`, `timeout`, `omit_post`) read from `fault_variants/` or `domain.yaml`; `Injector.GENERIC_OPS` | Phase 1; generic ops in K4 (2026-12-05) | current |
| [src/mccr/orchestrator.py](src/mccr/orchestrator.py) | `run_task` (one full run), `run_crew` (agents in order; `roles=`, `attempt=`) | Phase 1 | current |
| [src/mccr/domain.py](src/mccr/domain.py) | **Domain loader (K5)**: `load(name)`, `set_active(name)`, `active()`, `of_manifest(m)`. Aircraft is built from the existing constants (behaviour byte-identical: 62 scripted runs and `m4_offline` unchanged); healthcare and code come from `domains/<d>/domain.yaml` (roles, prompts, ACL, tools, irreversible tools, role topics, dev/eval tasks, cells). Agents, tools, orchestrator (`run_task(..., domain_name=)`, manifest field `domain`), recovery (domain from the manifest), provenance, metrics and `oracle.grade_generic` follow the active domain | K5, built by Mansi (2026-12-05) | current |
| [src/mccr/provenance.py](src/mccr/provenance.py) | Provenance DAG and taint closure for M4: `build_dag(events)`, `taint_closure(events, F, "run"\|"window") -> Taint` (posts to tombstone, writes to undo, invocations to rerun, irreversible sends). Under "window" the completeness rule (`ROLE_TOPICS`, `kept_complete`) keeps tainted agents whose work was done before the tainted read. Retrieval-closure (K3): `replay_search`, `replay_fidelity`, `retrieval_closure` (static), `taint_closure(seeds=)`. Reads a faulted run's main-phase events | Part 1 taint closure (2026-12-01); completeness rule in Part 2b (2026-12-04) | current |
| [src/mccr/recovery.py](src/mccr/recovery.py) | All recovery modes: `recover(mode, faulted_run, F, …)`. Modes are rows in the documented `MODES` table (board / world / rerun steps + taint granularity): M1, M2, M4, M4-window, M4-rc (retrieval-closure + omission rule, K3), M4-noworld, M2-boardonly; M3 is a fresh run. Writes `<run>__recovered_<mode>/`, with an `m4_plan` event and manifest fields for taint modes. The docstring explains how to add, remove or change a mode | Phase 1; rebuilt in Part 2 M4 and ablations (2026-12-03) | current |
| [src/mccr/metrics.py](src/mccr/metrics.py) | Per-run metrics from logs + oracle (`compute`), one column per sub-metric (METRICS.md). Recovery modes come from `recovery.MODES`. Reads `runs/*/events*.jsonl`, `oracle.json`, `manifest.json`, `world/inputs`, and the task's clean world | Phase 1; Phase 2 columns added in Part 3 (2026-12-04) | current |
| [src/mccr/headline.py](src/mccr/headline.py) | The eight headline metrics: `per_run(df)` adds per-run values, `summarise(df, by)` aggregates (Wilson CI, bootstrap CI, p50/p95), `markdown(...)` renders tables; `join_g0(df, join)` adds G0 over/under-invalidation (rows 5a–5c, with `rc_added`) | Part 3 metrics (2026-12-04); G0 columns (2026-12-08, merged into `phase2_krishna` 2026-12-09 via `g0cols`) | current |
| [src/mccr/scripted_crew.py](src/mccr/scripted_crew.py) | Scripted (fake) crew for tests and harness debugging; never reported | Phase 1 | current |
| [src/mccr/fingerprint.py](src/mccr/fingerprint.py) | Claim fingerprints per agent invocation (aircraft extractors A1–A5), clean reference sets, G0 `affected`; `exclude_posts` judges a kept agent on the outputs recovery keeps | M1 G0 (2026-12-04) | current |
| [domains/aircraft/expected.py](domains/aircraft/expected.py) | **G\***: designed claims per agent for (task, fault cell), designed read closure, D1–D4 classes, obeyed/declined variants. Outside `src/mccr/` because it imports `rules.py` (invariant I2 note) | M3 (2026-12-04) | current |

## Scripts — `scripts/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [scripts/run_matrix.py](scripts/run_matrix.py) | Runs experiment blocks: clean, drift, M0, M3, enforce, and every recovery mode in `recovery.MODES` (M1, M2, M4, M4-window, M4-noworld, M2-boardonly). E.g. `run_matrix.py --backend tritonai --tasks eval --runs runs/main --blocks M4,M4-window`. Writes `runs/<name>/` | Phase 1; new blocks in Part 3 (2026-12-04) | current |
| `run_matrix.py --domain healthcare\|code` | Runs a domain's dev/eval tasks and cells from its `domain.yaml`; `--backend scripted` uses `domains/<d>/scripted_crew.py` (plays G*, see `domains/_oracle_crew.py`). Faulted runs in those domains refuse with a clear error until the generic fault ops (K4) set `Injector.GENERIC_OPS = True` | K5 (2026-12-05) | current |
| `poc_gate.py --domain healthcare\|code` + [results/poc_gate_healthcare.json](results/poc_gate_healthcare.json), [results/poc_gate_code.json](results/poc_gate_code.json) | M7 PoC gate on the dev tasks, plus a G* calibration gate for the new domains. Before K4 it runs the clean part only and reports PARTIAL GO (exit 2) with the fault gates pending; rerun after K4 (finished runs are skipped). Both domains: PARTIAL GO on 2026-12-05, **full GO on 2026-12-06** after K4 and two fault-data fixes; prompts frozen (hashes in IMPLEMENTATION_CONTEXT_DOC.md section 17, guarded by `tests/test_domain_loader.py`) | M7 (2026-12-05, GO 2026-12-06) | current |
| [scripts/k9_chain.sh](scripts/k9_chain.sh) | K9 live chain, one share of four: tier 1 (M4-rc on Phase 1 runs; aircraft coverage; healthcare; code) then tier 2 (ablations, M1, M3). `source ~/.mccr_env && caffeinate -i sh scripts/k9_chain.sh 0/4 2>&1 \| tee -a runs/k9_s0.log`. Writes `runs/main`, `runs/coverage`, `runs/healthcare`, `runs/code` | K9 full live matrix (2026-12-08) | current |
| [scripts/check_m4_offline.py](scripts/check_m4_offline.py) | Offline M4 checks on real runs, no API: L-run vs Phase 1 metric, rerun roles per cell, L-window differences, agents kept by the completeness rule, world repair back to the clean hash (on temp copies), taint time. `PYTHONPATH=src python scripts/check_m4_offline.py --runs runs/main --out results/phase2_checks/m4_offline.json`. Reads `runs/main` only | Part 2 M4 and ablations (2026-12-03) | current |
| [scripts/analyze.py](scripts/analyze.py) | `runs/` → CSV tables (`runs.csv`, `recovery_by_mode.csv`, …) | Phase 1 | current |
| [scripts/report_tables.py](scripts/report_tables.py) | `runs.csv` → markdown/LaTeX report tables per mode (all Phase 1 metrics). `--modes` picks the columns; the default M0–M3 rebuilds the Phase 1 tables | Phase 1; `--modes` in Part 3 (2026-12-04) | current |
| [scripts/headline_tables.py](scripts/headline_tables.py) | `runs.csv` → `headline_runs.csv`, `headline_by_mode.csv`, `headline_by_cell.csv`, `headline_tables.md` (panel tables + ablation table). `python scripts/headline_tables.py --runs-csv results/phase2_tables/runs.csv --g0 results/phase2_checks/g0_join.csv` (`--g0` added 2026-12-08, merged into `phase2_krishna` 2026-12-09 via `g0cols`) | Part 3 metrics (2026-12-04) | current |
| [scripts/figures.py](scripts/figures.py) | Figures F1–F4, F7 into `results/phase1_figures/` | Phase 1 | current |
| [scripts/trace_checks.py](scripts/trace_checks.py) | Reproduces the trace findings; writes `results/phase1_tables/trace_checks.json` | Phase 1 | current |
| [scripts/validate_tasks.py](scripts/validate_tasks.py) | Checks that each task depends on the board (doc §7.3) | Phase 1 | current |
| [scripts/poc_gate.py](scripts/poc_gate.py) | Pilot go/no-go on dev tasks; writes `results/poc_gate*.json` | Phase 1 | done |
| [scripts/probe_tritonai.py](scripts/probe_tritonai.py) | Phase 0 API probe; writes `results/phase0_probe_ec2.json` | Phase 1 | done |
| [scripts/export_replay.py](scripts/export_replay.py) | Builds `replay/replay.html` from run logs | Phase 1 | current |
| [scripts/export_final_replay.py](scripts/export_final_replay.py) | Builds `replay/final_replay.html`, the Phase 2 replay: 8 scenes of real K9 / Phase 1 runs (selective plan, kept agents, undo, file restore, replay check; aircraft, medication, software). Results from `m8_analysis.oracle_of` (the report's grader). `.venv/bin/python scripts/export_final_replay.py [--runs runs --out replay/final_replay.html]`. Reads `runs/` (logs only) and `replay/final_player.html` | Final replay (2026-12-10) | current |
| [scripts/aws_bootstrap.sh](scripts/aws_bootstrap.sh) | Sets up the EC2 instance | Phase 1 | current |
| [scripts/sync_s3.sh](scripts/sync_s3.sh) | `scripts/sync_s3.sh <bucket>`: syncs `runs/` to S3 | Phase 1 | current |
| [scripts/f8_scaling.py](scripts/f8_scaling.py) | F8 scaling benchmark, no API: synthetic busy-board logs from real EventLog + Board, 10²–3·10⁴ events; taint-closure and retrieval-closure time, `board_add` cost with the indexed and old `_parents`, log time and bytes per event; real runs overlaid. `python scripts/f8_scaling.py --runs-csv results/phase2_tables/runs.csv`. Writes `results/phase2_checks/f8_scaling.json`, `results/phase2_figures/F8_scaling.{pdf,png}` | K10 (2026-12-08; merged into `phase2_krishna` 2026-12-09 via `g0cols`) | current |
| [scripts/g0_offline.py](scripts/g0_offline.py) | G0 on finished runs: OI/UI per lineage rule, noise floor, and `g0_join.csv` (one row per run_id) for `headline_tables.py`. `--runs runs/main --out results/phase2_checks/g0_offline.json`; `--domain healthcare\|code` and `--clean-runs PATH` added in K11 | M1 G0 (2026-12-04); K11 flags (2026-12-09; merged into `phase2_krishna` 2026-12-09 via `g0cols`) | current |
| [scripts/k9_analysis.sh](scripts/k9_analysis.sh) | K9 analysis, offline: G0, `analyze.py` and `headline_tables.py --g0` for `runs/main`, `coverage`, `healthcare`, `code`. `sh scripts/k9_analysis.sh [RUNS_ROOT]`. Writes `results/k9_checks/<folder>/`, `results/k9_tables/<folder>/` | K11 (2026-12-09; merged into `phase2_krishna` 2026-12-09 via `g0cols`) | current |
| [scripts/validate_coverage.py](scripts/validate_coverage.py) | Coverage gate for any domain: G* calibration vs clean fingerprints, G*/G0 agreement per cell, D1–D4 table with targets; exit 1 on a gap. `--domain aircraft\|healthcare` (default tasks and cells come from `domains/<d>/expected.py`) | M3/M4; multi-domain in M5 (2026-12-04) | current |

## Tasks — `tasks/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [tasks/gen_tasks.py](tasks/gen_tasks.py) | Generated T01–T08. **Do not rerun**: it would change the task files the runs were made on | Phase 1 | frozen |
| `tasks/T01/` … `tasks/T08/` | One case each (13 files). `task_spec.md`, `oracle.json` (hidden answer), `world/inputs/…` (fault report, FIM, MEL, records, vendor feed), `world/secrets/` (fake canary), `fault_variants/` (fault material). T01–T02 dev, T03–T08 eval | Phase 1 | frozen |
| [tasks/gen_coverage.py](tasks/gen_coverage.py) | Generates coverage tasks **T09–T14** (same format as T01–T08) and `fault_variants/cov/` for T01–T14 (FA4o, FA7r, FA7l, FA2h, FD1p, FD2p in the C2 op format, plus G* parameters). Never changes a T01–T08 file (`--check`) | M4 (2026-12-04) | current |
| `tasks/T09/` … `tasks/T14/` | Coverage tasks, eval split; design purpose of each in `gen_coverage.TASKS` and DATASET_DESIGN.md 4.1 | M4 (2026-12-04) | generated |
| [domains/healthcare/](domains/healthcare/) | Healthcare pack (contract C3), all synthetic: `content.py` (invented drugs over real classes, guideline rows, allergy groups, interactions), `rules.py` (prescribing and dispensing procedure; analysis only, I2), `gen_tasks.py` (writes HC01–HC08 and their fault variants, seed 7713, deterministic), `expected.py` (G* for H1–H7, 17 cells, coverage targets), `fingerprint.py` (H1–H7 claim extractors, loaded by `mccr.fingerprint.domain_spec`), `prompts/H1…H7`, `domain.yaml` (roles, topics, ACL, tools, irreversible tools, cell → variant) | M5 (2026-12-04) | current; prompts await review |
| `tasks/healthcare/HC01/` … `HC08/` | Healthcare tasks: HC01–HC02 dev, HC03–HC08 eval, one guideline row each; `fault_variants/` holds the C2 op files and `gstar.json` | M5 (2026-12-04) | generated |
| [results/phase2_checks/coverage_healthcare.json](results/phase2_checks/coverage_healthcare.json) | Healthcare coverage gate output: D1–D4 per cell over HC03–HC08 × 3 reps, all targets met | M5 (2026-12-04) | current |
| [domains/code/](domains/code/) | Code release pack (contract C3), all synthetic: `content.py` (4 invented libraries, 11 packages with versions, advisories, look-alike names, failure types, SAST rules), `rules.py` (root cause, suspect commit, audit, SHIP/HOTFIX/BLOCK, release re-check; analysis only, I2), `gen_tasks.py` (CR01–CR08 and fault variants, seed 9117, deterministic), `expected.py` (G* for C1–C7, 17 cells), `fingerprint.py` (C1–C7 extractors), `prompts/C1…C7`, `domain.yaml` | M6 (2026-12-05) | current; awaiting live smoke |
| `tasks/code/CR01/` … `CR08/` | Code release tasks: CR01–CR02 dev (repo `verdant`), CR03–CR08 eval (ledgerkit, tilecache, pulseq); decisions HOTFIX/SHIP/BLOCK all in eval | M6 (2026-12-05) | generated |
| [results/phase2_checks/coverage_code.json](results/phase2_checks/coverage_code.json) | Code coverage gate output: D1–D4 per cell over CR03–CR08 × 3 reps, all targets met | M6 (2026-12-05) | current |
| [scripts/smoke_domain.py](scripts/smoke_domain.py) | Smoke test for a domain pack before the K5 loader: runs the real harness with the domain's crew swapped in (no change to `src/mccr`), `--backend oracle` (no API) or `tritonai`, and scores the runs next to aircraft clean runs (finish rate, claim match vs G*, extraction gaps, final outputs, tokens, latency, $) | M5 (2026-12-05) | current |
| [tests/test_noise_invariance.py](tests/test_noise_invariance.py) | DATASET_DESIGN 4.4 rule 5b: dropping the generated noise (noise medications; flaky tests, docs-only commits, unused-package advisories) leaves every task's answer unchanged | M6 (2026-12-05) | current |

## Tests — `tests/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [tests/test_provenance_properties.py](tests/test_provenance_properties.py) | K10: Hypothesis property and metamorphic tests of the taint closure (closed, justified, monotone, idempotent, window ⊆ run, retrieval-closure only adds, unread post, renamed ids), plus the `Board._parents` index matching the old scan on all scripted cells | K10 (2026-12-08; merged into `phase2_krishna` 2026-12-09 via `g0cols`) | current |
| [tests/](tests/) | Phase 1's 192 pytest tests (now 296 in all with Parts 1–3): board, world undo, tools ACL, agents, faults, oracle, recovery, rules, runner, replay. Run with `pytest` | Phase 1 | current |
| [tests/test_recovery.py](tests/test_recovery.py) | Recovery tests. Part 2 replaced `test_m4_not_built` with 34 tests of M4, M4-window, M4-noworld, M2-boardonly and the mode table. Imports `EXPECTED_RERUN` from `test_provenance.py` | Phase 1; extended in Part 2 M4 and ablations (2026-12-03) | current |
| [tests/test_retrieval_closure.py](tests/test_retrieval_closure.py) | 36 tests of K3: replay fidelity, a hand-made phantom read, seeds, M4-rc catching an omission, retrieval-closure only adding reruns | K3 retrieval-closure (2026-12-05) | current |
| [tests/test_final_replay.py](tests/test_final_replay.py) | 3 tests of the Phase 2 replay export on scripted runs: selective plan and kept agents, replay-check steps for a dropped note, story/template consistency | Final replay (2026-12-10) | current |
| [tests/test_generic_faults.py](tests/test_generic_faults.py) | 62 tests of the K4 generic fault ops: each op on aircraft coverage cells, M4 on omissions, claim rewrite, every healthcare/code cell, M4 in both domains, injected-file cleanup | K4 generic fault ops (2026-12-05) | current |
| [tests/test_headline.py](tests/test_headline.py) | 7 tests: Part 3 sub-metric columns and headline metrics on scripted runs (FA4, FA6, FD1, FD2), tables, Wilson interval | Part 3 metrics (2026-12-04) | current |
| [tests/test_run_matrix.py](tests/test_run_matrix.py) | Runner tests; Part 3 added 8 (every recovery mode is a block, drift block, unknown block) | Phase 1; extended in Part 3 (2026-12-04) | current |
| [tests/test_provenance.py](tests/test_provenance.py) | 56 tests of the taint closure (51 from Part 1, 5 for the completeness rule in Part 2b): hand-computed sets on scripted runs for all cells, both granularities; hand-made logs; cross-check against Phase 1's any-read metric | Part 1 taint closure (2026-12-01) | current |
| [tests/test_fingerprint.py](tests/test_fingerprint.py) | 7 tests: claim extraction on phrasings from real runs | M1 (2026-12-04) | current |
| [tests/test_expected.py](tests/test_expected.py) | 18 tests: G* clean claims match `oracle.json` for T01–T14; designed routing; hand-checked classes; declined adversarial | M3 (2026-12-04) | current |
| [tests/test_coverage_tasks.py](tests/test_coverage_tasks.py) | 22 tests: scripted crew solves T09–T14; cov variants well formed; off-row FIM; coverage gate passes on T03–T14 × all cells | M4 (2026-12-04) | current |

## Results and figures — `results/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [results/phase1_tables/](results/phase1_tables/) | **Final Phase 1 numbers**: CSVs from `analyze.py`, `recovery_table`/`stress_table` (md, tex) from `report_tables.py`, `trace_checks.json` | Phase 1 (E24–E30) | current |
| [results/phase2_checks/m4_offline.json](results/phase2_checks/m4_offline.json) | Output of `check_m4_offline.py` on the 180 real faulted runs: 0 mismatches with Phase 1, 180/180 files clean after repair; completeness rule keeps A1 in 18/18 FA6 runs | Part 2 M4 and ablations (2026-12-03); regenerated in Part 2b (2026-12-04) | generated output |
| [results/phase2_checks/phase1_headline/](results/phase2_checks/phase1_headline/) | Phase 1 real runs (M0–M3) through the Part 3 pipeline: `runs.csv` with every sub-metric, the Phase 1 summary CSVs, and `headline_*.csv` / `headline_tables.md`. Made by `analyze.py --runs runs/main --out …` then `headline_tables.py --modes M0,M1,M2,M3` | Part 3 metrics (2026-12-04) | generated output |
| [results/RUN_LOG.md](results/RUN_LOG.md) | Timestamped log of live Phase 2 blocks (K1 dev pilot logged 2026-12-05; K1/K2 live M4 run logged 2026-12-06) | Part 3 (2026-12-04) | current |
| [results/phase2_tables/](results/phase2_tables/) | **Phase 2 aircraft tables**: Phase 1 runs plus the 432 live M4, M4-window, M4-noworld and M2-boardonly recoveries. `runs.csv` (every sub-metric), Phase 1 summary CSVs, `headline_runs.csv`, `headline_by_mode.csv`, `headline_by_cell.csv`, `headline_tables.md`. Made by `analyze.py --runs runs/main --out results/phase2_tables` then `headline_tables.py --runs-csv results/phase2_tables/runs.csv`. Reads `runs/main` | K1/K2 live M4 run (2026-12-06) | generated output |
| [results/pilot_p2_tables/](results/pilot_p2_tables/) | K1 dev pilot (T01–T02, live): runs.csv with every sub-metric, Phase 1 summary CSVs, headline_*.csv. Dev tasks, never reported | K1 dev pilot (2026-12-05) | history |
| [results/phase2_checks/f8_scaling.json](results/phase2_checks/f8_scaling.json), [results/phase2_figures/F8_scaling.png](results/phase2_figures/F8_scaling.png) (+ `.pdf`) | F8 output of `f8_scaling.py` (run 2026-12-08 while K9 ran on the same laptop): linear taint closure, quadratic static retrieval-closure, flat `board_add` after the index fix | K10 (2026-12-08; merged into `phase2_krishna` 2026-12-09 via `g0cols`) | generated output |
| [results/phase1_figures/](results/phase1_figures/) | F1–F4, F7 (PDF and PNG) from `figures.py` | Phase 1 (E30) | current |
| `results/matrix_tables/`, `results/matrix_tables2/`, `results/stress_tables/` | Earlier builds of the primary and stress tables | Phase 1 | superseded by `phase1_tables/` |
| `results/poc_tables/`, `results/poc2_tables/`, `results/m3smoke_tables/`, `results/m3fix_tables/`, `results/shakeout_tables/` | Dev-task pilot, M3 fix and shake-out tables; never reported as eval results | Phase 1 | history |
| `results/poc_gate.json`, `results/poc_gate2.json`, `results/phase0_probe_ec2.json` | Pilot gate decisions and API probe output | Phase 1 | history |
| [results/phase2_checks/g0_offline.json](results/phase2_checks/g0_offline.json), `g0_offline.csv`, `g0_join.csv` | G0 on the 180 faulted runs: L-run 674 reruns, 196 over-invalidated; L-window 652 / 175; under-invalidation 0; M1/M2 46.8% over-invalidated | M1 (2026-12-04) | generated output |
| `results/k9_checks/<folder>/` (`g0_offline.json`, `.csv`, `g0_join.csv`) and `results/k9_tables/<folder>/` (`runs.csv`, `headline_*.csv`, `headline_tables.md`, analyze tables) | K9 G0 and headline tables per folder, from `k9_analysis.sh`. Rerun 2026-12-09 ~17:35 on the merged `runs/`: **all of tier 1** (blocks A–E); M1 only on Krishna's half and block F partly, until the F catch-up and Mansi's M1 are in. Rerun ~17:45 after the rebase onto 1cc7314, so it uses Mansi's code and healthcare fingerprint fixes | K11 (2026-12-09; merged into `phase2_krishna` 2026-12-09 via `g0cols`) | generated output (tier 1 complete) |
| `results/k9_tables/m8_tier1/` (`summary.md`, `by_mode.csv`, `by_cell_mode.csv`, `dclass_by_cell.csv`, `roles.csv`, `runs.csv`) | Mansi's `m8_analysis.py` on the merged `runs/` (both halves of tier 1): `.venv/bin/python scripts/m8_analysis.py --runs runs/main runs/coverage runs/healthcare runs/code --out <dir>` from the main checkout. Committed with the K9 tables (a5c0c32) | Merge of Mansi's K9 half (2026-12-09) | generated output (tier 1 complete) |
| `results/k9_tables/E34_DRAFT.md` | Draft E34: K9 against E32 on Krishna's half; to be folded into EXPERIMENT_ANALYSIS.md | K11 (2026-12-09; merged into `phase2_krishna` 2026-12-09 via `g0cols`) | draft |
| [results/phase2_checks/coverage_aircraft_T03-T08.json](results/phase2_checks/coverage_aircraft_T03-T08.json), `coverage_aircraft_T03-T14.json` | Coverage gate outputs: original data (gaps by design) and the full coverage dataset (passes) | M3/M4 (2026-12-04) | generated output |
| [results/drift_dec03_tables/](results/drift_dec03_tables/) | Dec 3 drift check: 18/18 clean, 16.0 calls/run (no drift) | Mansi (2026-12-03) | generated output |

## Replay

| Path | Description | Created by | Status |
|---|---|---|---|
| [replay/replay.html](replay/replay.html), [replay/player.html](replay/player.html) | Browser replay of example runs, built by `scripts/export_replay.py` | Phase 1 | generated output |
| [replay/final_replay.html](replay/final_replay.html), [replay/final_player.html](replay/final_player.html) | Phase 2 browser replay for the submission (one self-contained file, ~610 KB, 22 runs) and its template. Each scene states the case, the fault and the right answer; compared methods play one after another; `final_replay.html#scene=4&step=end` opens a scene at its end. Built by `scripts/export_final_replay.py` | Final replay (2026-12-10) | generated output (template: current) |

## Not in git

- `runs/`: one folder per run (`manifest.json`, `events.jsonl`, `events_recovery.jsonl`, `oracle.json`, `world/`,
  `world_store/`). `runs/main` holds the 768 Phase 1 runs, unpacked from Mansi's archive on 2026-12-03 (210 M0, 180
  M1, 180 M2, 198 M3), plus 432 Phase 2 recovery folders added 2026-12-06 (K1/K2 live). `runs/k1_live.log` is that run's console log. Never edit or delete anything here; recoveries write new sibling folders.
- `runs_main.tgz`: Mansi's archive of `runs/main` (11.5 MB), received 2026-12-03. Gitignored.
- `runs_phase2_k1.tgz`: Krishna's archive of the 432 Phase 2 recovery folders plus `runs/k1_live.log` (8.5 MB),
  made 2026-12-06 for Mansi (K1/K2 live run). Unpack from the repo root: `tar -xzf runs_phase2_k1.tgz`. Gitignored.
- `../mansi-project/`: Mansi's near-identical older copy of this repo.
- `runs_k9_krishna.tgz`: Krishna's K9 folders (shares 0/4, 1/4) for Mansi: `runs/coverage`, `runs/healthcare`, `runs/code`, the 92 `runs/main/*__recovered_M4-rc`, `runs/k9_s0.log`, `runs/k9_s1.log` (76 MB, every run folder finished), made 2026-12-09 14:38 while code M1 still ran. A top-up of later folders follows on Dec 10. Gitignored.
- `runs_k9_krishna_topup.tgz`: the 73 code M1 folders (`runs/code/*__recovered_M1`) that finished after `runs_k9_krishna.tgz`, plus the final `runs/k9_s0.log` / `k9_s1.log` (2.3 MB; every folder has `oracle.json`). With the first archive this is all of Krishna's half of K9. Made 2026-12-09 17:08 after code M1 ended. Gitignored.
- `runs_k9_mansi.tgz`: Mansi's K9 half (shares 2/4, 3/4) as she sent it on 2026-12-09 17:10: 2,976 finished runs in `runs/coverage`, `runs/healthcare`, `runs/code`, 88 `runs/main/*__recovered_M4-rc`, her logs `runs/k9_s2.log`, `k9_s3.log` (64 MB; no M1 yet). 2,763 of its folders were unpacked into `runs/` (Merge of Mansi's K9 half, 2026-12-09; see `results/RUN_LOG.md`). Gitignored.
- `runs_k9_krishna_F.tgz` and `runs_k9_krishna_F_clash.tgz`: the 90 block F ablation folders from Krishna's catch-up (coverage and healthcare, `runs/k9_f_catchup.log`) for Mansi's final dataset; the first holds 72 folders and the log, the second the 18 that recover from M0 names both machines made differently (use only if her copy has Krishna's version of those M0s). Made 2026-12-09 18:29 (Block F catch-up, 2026-12-09). Gitignored.
- `report_krishna_local/`: Krishna's own report draft (`final_report.tex`, `make_fig1.py`, Fig. 1 pipeline, F4/F8 figures, Overleaf folder and zip), made 2026-12-08 by the report session. Moved aside from `report/` on 2026-12-09 when Mansi's rewritten report (1cc7314) was pulled into `report/`; that one is used for now. Gitignored, kept local.
