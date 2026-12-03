# INDEX.md — what every file is and which task made it

Paths are relative to the project root. **"Phase 1"** means files that existed before [plan.md](plan.md) started
on 2026-12-01: built Oct 30 – Nov 3 for the Phase 1 report, first committed Nov 3. Task names for newer files match
`plan.md`.

## Planning and documentation

| Path | Description | Created by | Status |
|---|---|---|---|
| [plan.md](plan.md) | Phase 2 planning and progress log, grouped by date to Dec 10 | Part 0 setup (2026-12-01) | current |
| [phase_2_plan.md](phase_2_plan.md) | **Old.** Krishna's self-contained Phase 2 plan: project summary, Phase 1 results, Phase 2 aim and targets, Parts 2–6, experiment design and expectations, schedule to Dec 10, risks, report outline, commands | Full Phase 2 plan document (2026-12-02) | superseded by `PHASE2_PLAN.md` (2026-12-03); kept as a record |
| [PHASE2_PLAN.md](PHASE2_PLAN.md) | **The Phase 2 plan in force.** Mansi's joint plan, version 3 (2026-12-02 night): literature positioning, rubric scorecard, core M4 method, research additions (retrieval-closure, replay-ablation and early cutoff, property tests, precision ladder), ground truth G0, busy board, experiments and cut order, schedule and owners, repo workflow, commands. Version 2 came in Mansi's commit f9654fb; version 3 committed on `phase2_krishna` | Mansi; adopted by Krishna (2026-12-03) | current |
| [INDEX.md](INDEX.md) | This catalogue | Part 0 setup (2026-12-01) | current |
| [README.md](README.md) | Project overview and how to run it | Phase 1 | current |
| [IMPLEMENTATION_CONTEXT_DOC.md](IMPLEMENTATION_CONTEXT_DOC.md) | Design source of truth (§0–19): hypotheses, rules, metrics, log schema, Phase 2 spec (§11), decision log (§17). §4.2 (added by Mansi in f9654fb, 2026-12-02) holds the assignment's Phase 2 assessment requirements and checklists: read it before any Phase 2 work | Phase 1 | current |
| [EXPERIMENT_ANALYSIS.md](EXPERIMENT_ANALYSIS.md) | Append-only experiment diary, E00–E31 (E31, added by Mansi in f9654fb: Phase 2 assessment requirements recorded in doc §4.2). New entries start at E32 | Phase 1 | current, append only |
| [ANALYST_GUIDE.md](ANALYST_GUIDE.md) | How to read runs, tables and logs; rules for analysis | Phase 1 | current |
| [PHASE1_REPORT.md](PHASE1_REPORT.md) | Phase 1 report in Markdown ("When Restart Is Not Recovery…") | Mansi, Phase 1 report files (committed 2026-12-02, f9654fb) | current |
| [phase1_report_fixed.tex](phase1_report_fixed.tex), [phase1_report_fixed.pdf](phase1_report_fixed.pdf) | Phase 1 report, LaTeX source (two-column) and compiled PDF | Mansi, Phase 1 report files (committed 2026-12-02, f9654fb) | current |
| [figures/figure1_architecture.html](figures/figure1_architecture.html), [figures/figure1_architecture.png](figures/figure1_architecture.png) | Report Figure 1, the system architecture diagram (HTML source and PNG) | Mansi, Phase 1 report files (committed 2026-12-02, f9654fb) | current |
| [docs/M4_VALUE.md](docs/M4_VALUE.md) | What M4 must beat M1–M3 on, with Phase 1 numbers | Phase 1 | current |
| [docs/PHASE1_REPORT_SOURCES.md](docs/PHASE1_REPORT_SOURCES.md) | Which file backs each Phase 1 report number | Phase 1 | current |
| [docs/PROJECT_GUIDE.html](docs/PROJECT_GUIDE.html) | Self-contained HTML project guide. Built by `docs/build_guide.py` from `docs/guide_src/` and the markdown docs | Phase 1 | generated output |
| [docs/build_guide.py](docs/build_guide.py) | Builds `PROJECT_GUIDE.html`: `python docs/build_guide.py` | Phase 1 | current |
| [docs/guide_figs.py](docs/guide_figs.py) | Inline SVG diagrams for the guide | Phase 1 | current |
| [docs/guide_src/](docs/guide_src/) | Hand-written HTML/CSS/JS tabs and log summaries for the guide | Phase 1 | current |
| [aws/README.md](aws/README.md) | Runbook for the EC2 instance (`mccr`, later `mccr-2`) | Phase 1 | current |

Note: `.gitignore` ignores `docs/`, so new files there must be added with `git add -f`. Since f9654fb it also ignores `.DS_Store`.

## Configuration and prompts

| Path | Description | Created by | Status |
|---|---|---|---|
| [config/model.yaml](config/model.yaml) | Model id, temperature 0, max_tokens, timeouts | Phase 1 | current |
| [config/phase1.yaml](config/phase1.yaml) | Task splits, fault cells, stress cells, block priority | Phase 1 | current |
| [prompts/](prompts/) | System prompts `A1_fault_analyst.md` … `A5_dispatch_parts.md`, plus `verifier.md` (M3). Frozen after the PoC gate; their hashes are logged per run | Phase 1 | frozen |
| [pyproject.toml](pyproject.toml), [requirements.txt](requirements.txt) | Python 3.12 package and pinned dependencies | Phase 1 | current |

## Library code — `src/mccr/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [src/mccr/schema.py](src/mccr/schema.py) | Record types (AgentCtx, Post, …) and `SCHEMA_VERSION` | Phase 1 | current |
| [src/mccr/logging.py](src/mccr/logging.py) | Append-only JSONL `EventLog`; `read_events` | Phase 1 | current |
| [src/mccr/board.py](src/mccr/board.py) | Shared board: BM25 search, provenance (`parents_run`/`parents_window`), tombstones, `from_events` rebuild | Phase 1 | current |
| [src/mccr/world.py](src/mccr/world.py) | Run file tree: snapshot/restore, undo log (`undo_writes`), tree hash; `outbox/` excluded | Phase 1 | current |
| [src/mccr/tools.py](src/mccr/tools.py) | `ToolRunner` (ACL, policy, logging); `VerifiedToolRunner` for M3 | Phase 1 | current |
| [src/mccr/agents.py](src/mccr/agents.py) | ReAct loop for one agent invocation | Phase 1 | current |
| [src/mccr/llm.py](src/mccr/llm.py) | `TritonAIClient` (live) and `ScriptedClient` (tests) | Phase 1 | current |
| [src/mccr/rules.py](src/mccr/rules.py) | True domain rules, hidden from agents | Phase 1 | current |
| [src/mccr/oracle.py](src/mccr/oracle.py) | Grades a run against `tasks/<T>/oracle.json`; wrong-message check | Phase 1 | current |
| [src/mccr/faults.py](src/mccr/faults.py) | Fault cells and the `Injector` (FA1–FA6, FD1–FD2) | Phase 1 | current |
| [src/mccr/orchestrator.py](src/mccr/orchestrator.py) | `run_task` (one full run), `run_crew` (agents in order; `roles=`, `attempt=`) | Phase 1 | current |
| [src/mccr/provenance.py](src/mccr/provenance.py) | Provenance DAG and taint closure for M4: `build_dag(events)`, `taint_closure(events, F, "run"\|"window") -> Taint` (posts to tombstone, writes to undo, invocations to rerun, irreversible sends). Reads a faulted run's main-phase events | Part 1 taint closure (2026-12-01) | current |
| [src/mccr/recovery.py](src/mccr/recovery.py) | Recovery modes M1–M3. M4 to be added in Part 2 | Phase 1 | current; changes in Part 2 |
| [src/mccr/metrics.py](src/mccr/metrics.py) | Per-run metrics from logs + oracle (`compute`). Reads `runs/*/events*.jsonl`, `oracle.json` | Phase 1 | current |
| [src/mccr/scripted_crew.py](src/mccr/scripted_crew.py) | Scripted (fake) crew for tests and harness debugging; never reported | Phase 1 | current |

## Scripts — `scripts/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [scripts/run_matrix.py](scripts/run_matrix.py) | Runs experiment blocks (clean, M0, M1, M2, M3): `run_matrix.py --backend tritonai --tasks eval --blocks M0,M2,M1,M3 --runs runs/main`. Writes `runs/<name>/` | Phase 1 | current; new modes in Part 3 |
| [scripts/analyze.py](scripts/analyze.py) | `runs/` → CSV tables (`runs.csv`, `recovery_by_mode.csv`, …) | Phase 1 | current |
| [scripts/report_tables.py](scripts/report_tables.py) | `runs.csv` → markdown/LaTeX report tables per mode | Phase 1 | current |
| [scripts/figures.py](scripts/figures.py) | Figures F1–F4, F7 into `results/phase1_figures/` | Phase 1 | current |
| [scripts/trace_checks.py](scripts/trace_checks.py) | Reproduces the trace findings; writes `results/phase1_tables/trace_checks.json` | Phase 1 | current |
| [scripts/validate_tasks.py](scripts/validate_tasks.py) | Checks that each task depends on the board (doc §7.3) | Phase 1 | current |
| [scripts/poc_gate.py](scripts/poc_gate.py) | Pilot go/no-go on dev tasks; writes `results/poc_gate*.json` | Phase 1 | done |
| [scripts/probe_tritonai.py](scripts/probe_tritonai.py) | Phase 0 API probe; writes `results/phase0_probe_ec2.json` | Phase 1 | done |
| [scripts/export_replay.py](scripts/export_replay.py) | Builds `replay/replay.html` from run logs | Phase 1 | current |
| [scripts/aws_bootstrap.sh](scripts/aws_bootstrap.sh) | Sets up the EC2 instance | Phase 1 | current |
| [scripts/sync_s3.sh](scripts/sync_s3.sh) | `scripts/sync_s3.sh <bucket>`: syncs `runs/` to S3 | Phase 1 | current |

## Tasks — `tasks/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [tasks/gen_tasks.py](tasks/gen_tasks.py) | Generated T01–T08. **Do not rerun**: it would change the task files the runs were made on | Phase 1 | frozen |
| `tasks/T01/` … `tasks/T08/` | One case each (13 files). `task_spec.md`, `oracle.json` (hidden answer), `world/inputs/…` (fault report, FIM, MEL, records, vendor feed), `world/secrets/` (fake canary), `fault_variants/` (fault material). T01–T02 dev, T03–T08 eval | Phase 1 | frozen |

## Tests — `tests/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [tests/](tests/) | 192 pytest tests: board, world undo, tools ACL, agents, faults, oracle, recovery, rules, runner, replay. Run with `pytest` | Phase 1 | current |
| [tests/test_provenance.py](tests/test_provenance.py) | 51 tests of the taint closure: hand-computed sets on scripted runs for all cells, both granularities; hand-made logs; cross-check against Phase 1's any-read metric | Part 1 taint closure (2026-12-01) | current |

## Results and figures — `results/`

| Path | Description | Created by | Status |
|---|---|---|---|
| [results/phase1_tables/](results/phase1_tables/) | **Final Phase 1 numbers**: CSVs from `analyze.py`, `recovery_table`/`stress_table` (md, tex) from `report_tables.py`, `trace_checks.json` | Phase 1 (E24–E30) | current |
| [results/phase1_figures/](results/phase1_figures/) | F1–F4, F7 (PDF and PNG) from `figures.py` | Phase 1 (E30) | current |
| `results/matrix_tables/`, `results/matrix_tables2/`, `results/stress_tables/` | Earlier builds of the primary and stress tables | Phase 1 | superseded by `phase1_tables/` |
| `results/poc_tables/`, `results/poc2_tables/`, `results/m3smoke_tables/`, `results/m3fix_tables/`, `results/shakeout_tables/` | Dev-task pilot, M3 fix and shake-out tables; never reported as eval results | Phase 1 | history |
| `results/poc_gate.json`, `results/poc_gate2.json`, `results/phase0_probe_ec2.json` | Pilot gate decisions and API probe output | Phase 1 | history |

## Replay

| Path | Description | Created by | Status |
|---|---|---|---|
| [replay/replay.html](replay/replay.html), [replay/player.html](replay/player.html) | Browser replay of example runs, built by `scripts/export_replay.py` | Phase 1 | generated output |

## Not in git

- `runs/`: one folder per run (`manifest.json`, `events.jsonl`, `events_recovery.jsonl`, `oracle.json`, `world/`,
  `world_store/`). The 768 Phase 1 runs (`runs/main`) are not on this machine; Part 0 gets them from Mansi. Never
  edit or delete anything here.
- `../mansi-project/`: Mansi's near-identical older copy of this repo.
