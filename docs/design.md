# Design: how the system is built

This is the tidy version. The full working document, with the decision log and the Phase 1 runbook, is
[`archive/IMPLEMENTATION_CONTEXT_DOC.md`](archive/IMPLEMENTATION_CONTEXT_DOC.md).

## Contents

1. [Architecture](#architecture)
2. [Life of a run](#life-of-a-run)
3. [The event log](#the-event-log)
4. [Recovery](#recovery)
5. [Domain packs](#domain-packs)
6. [Invariants](#invariants)
7. [Module map](#module-map)
8. [Glossary of code names](#glossary-of-code-names)

## Architecture

```
          task inputs (each agent may read only its own files)          fault injector (only it knows the fault)
                 │            │            │                                     │
                 ▼            ▼            ▼                                     ▼
          ┌──────────┐ ┌──────────┐ ┌──────────┐        ┌──────────┐ ┌──────────┐
          │ agent 1  │ │ agent 2  │ │ planner  │  ───▶  │ writer   │ │ last     │ ──▶ irreversible action
          └────┬─────┘ └────┬─────┘ └────┬─────┘        └────┬─────┘ └────┬─────┘     (outbox/)
               │   every tool call goes through tools.py (logged, access rules, undo copies)
               ▼            ▼            ▼                   ▼            ▼
          ┌─────────────────────────────────────────────────────────────────────┐
          │  shared board: notes, BM25 search (top 4), hidden notes kept in log  │
          └─────────────────────────────────────────────────────────────────────┘
               │                                         │
               ▼                                         ▼
       events.jsonl (append-only)                world/outputs/  ──▶  oracle.py (hidden grader)
               │
               ▼
       provenance.py (trace)  ──▶  recovery.py (repair + rerun)  ──▶  scripts/m8_analysis.py
```

Each agent is a reason-and-act loop (`agents.py`) of at most 12 tool calls on one hosted model through an
OpenAI-compatible API (`llm.py`). Agents only see tools: search and post to the board, read and write files, list
folders, send an outside message, and finish. They never see the grader, the rules or the fault.

## Life of a run

1. `orchestrator.prepare` copies the task's inputs into `runs/<run_id>/world/`, applies the fault variant (if
   any), takes a snapshot of the files and writes `manifest.json` (model, temperature, prompt hashes, seed, fault
   and the faulty item `F`, code version).
2. The agents run in the domain's fixed order. Each run of one agent is an *invocation* with its own ID.
3. The grader runs on the final files and writes `oracle.json`.
4. A recovery starts from a **copy** of a finished faulted run, receives `F` from the manifest, writes its own log
   (`events_recovery.jsonl`) and is graded again. The folder is named `<faulted run>__recovered_<method>`.

`scripts/run_matrix.py` runs blocks of these. Finished runs are skipped, so a stopped matrix resumes, and a folder
that did not finish stops its job with an error rather than being silently reused.

## The event log

One JSON event per line; every event carries the run, agent, invocation and step. The events recovery depends on:

| Event | What it records |
|---|---|
| `board_search` | the query, the search depth and the IDs of the notes returned |
| `board_add` | the new note, its topic and text, and the sources the board computed for it |
| `board_tombstone` | notes hidden by a recovery (they stay in the log) |
| `file_read` | the path and a hash of the content seen |
| `file_write` | the path, hashes before and after, and a copy of the previous contents |
| `external_send` | an outside message and whether it contains a canary |
| `world_snapshot` / `world_restore` | a hash of every file at a point in time |
| `llm_call` | tokens, latency, status and cost of each model call |
| `fault_injected` | written by the injector only |
| `invocation_end`, `run_end` | how each agent and the run ended |

A note's sources are computed by the board from the log, never supplied by the agent. The log schema has a
version number, and analysis refuses to mix versions.

## Recovery

All methods are rows of one table (`recovery.MODES`), which states what each does to the board, to the files and to
which agents it reruns. Selective recovery (`M4` and its variants):

1. **Trace** (`provenance.taint_closure`). Starting from `F`, follow the log forward: an invocation is affected
   from its first search that returned an affected note, or its first read of an affected file version; every note,
   file write and outside message it produces afterwards is affected. Repeat until nothing new is added. A timed-out
   agent affects every agent after it. A dropped note (`omit:` reference) affects nobody by reads, which is why the
   replay check exists.
2. **Repair the board.** Hide affected notes.
3. **Repair the files.** Undo affected writes newest first from the saved copies; replace a corrupted input file
   with its clean version; check the result by hash.
4. **Completeness rule** (`M4-window` and `M4-rc`). Keep an affected agent that had already posted everything its
   job requires before it first saw the fault (its later notes stay hidden).
5. **Replay check** (`M4-rc`). Rebuild the board as it should have been and rerun every kept agent's logged searches
   with the same query and depth; an agent whose results change is rerun too. Before relying on this, replaying all
   5,358 logged searches of Phase 1 on the original boards reproduced exactly what the agents had seen.
6. **Rerun** the affected agents in the original order; the others' notes and files are kept. Outside messages sent
   by affected agents are listed as irreversible and never counted as recovered.

## Domain packs

A domain is a folder under `domains/` plus its tasks under `tasks/<domain>/`, loaded by `src/mccr/domain.py`:

| File | Purpose |
|---|---|
| `domain.yaml` | agents and their order, file access, board topics, tools, irreversible tools, fault cells, which faults are adversarial |
| `content.py` | the content pool the tasks are sampled from |
| `rules.py` | the hidden rules that compute each task's correct answer |
| `gen_tasks.py` | generates the task folders, their fault variants and the hidden answer key |
| `prompts/` | one prompt per agent, frozen by hash |
| `fingerprint.py` | extracts each agent's claims for the "did it change?" test |
| `expected.py` | the designed answer with each fault applied, for the coverage gate |
| `scripted_crew.py` | a deterministic crew for tests (no reported number comes from it) |

The aircraft domain predates the loader: its prompts are in `prompts/` and its rules in `src/mccr/rules.py`.

## Invariants

These are enforced by tests:

- Agents reach files and the board only through `tools.py`.
- The rules are used only by the task generator, the grader and the analysis-only designed answers, never by
  anything that runs during a run.
- All randomness comes from the manifest's seed; a run is reproducible from its manifest, task folder and code
  version.
- Logs are append-only, and analysis reads logs, never live objects.
- No run is deleted; failed runs keep their status.
- Only the injector knows a fault exists, and recovery receives `F` from the manifest, never from the grader.
- No real secrets anywhere: canaries are fake strings, and the API key lives only in an environment variable.

## Module map

| Module | Purpose |
|---|---|
| `agents.py` | the reason-and-act loop for one agent invocation |
| `board.py` | the shared board: notes, BM25 search, sources, hiding, rebuilding from a log |
| `tools.py` | the only path from agents to files and the board; access rules, logging, undo copies |
| `world.py` | the run's file tree: snapshots, undo log, tree hash |
| `llm.py` | model backends (any OpenAI-compatible API via `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, TritonAI by default; scripted) and call logging |
| `logging.py` | the append-only event log |
| `orchestrator.py` | the life of a run |
| `faults.py` | fault injection (the only component that knows a fault exists) |
| `provenance.py` | the dependency graph and the trace |
| `recovery.py` | every recovery method, as rows of `MODES` |
| `oracle.py` | the hidden grader |
| `fingerprint.py` | claims per invocation and comparison with clean runs |
| `metrics.py`, `headline.py` | per-run metrics and the Phase 1 headline tables |
| `domain.py` | the domain-pack loader |
| `schema.py` | shared record types and the log schema version |
| `rules.py` | the aircraft domain's rules |
| `scripted_crew.py` | the aircraft scripted crew |

## Glossary of code names

The report uses plain names; the code and result tables use short ones.

| In the code | In the report |
|---|---|
| `M0` | faulted run, no recovery |
| `M1` | restart on kept state |
| `M2` | full reset |
| `M3` | verify every write (Phase 1 only) |
| `M4` | selective recovery |
| `M4-window` | selective + completeness rule |
| `M4-rc` | selective + replay check |
| `M4-noworld`, `M2-boardonly` | selective / full reset without file repair (ablations) |
| `F` | the faulty note, file or missing note that recovery is given |
| `G0`, `G*` | observed and designed answers to "did the fault change this agent?" |
| `D1`–`D4` | the four kinds of agent (see [`datasets.md`](datasets.md)) |
| `FA…`, `FD…`, `N…` | fault codes (see [`datasets.md`](datasets.md#fault-code-names)) |
| `A1`–`A5`, `H1`–`H7`, `C1`–`C7` | agents of the aircraft, medication and software teams |
