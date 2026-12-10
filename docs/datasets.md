# Datasets: the three agent teams, their tasks and their faults

This is the tidy version. The full working document, with every design decision, is
[`archive/DATASET_DESIGN.md`](archive/DATASET_DESIGN.md).

## Contents

1. [Why the dataset had to be rebuilt](#why-the-dataset-had-to-be-rebuilt)
2. [Two ground truths](#two-ground-truths)
3. [How each kind of agent was made to occur](#how-each-kind-of-agent-was-made-to-occur)
4. [The three domains](#the-three-domains)
5. [Realism rules](#realism-rules)
6. [Fault code names](#fault-code-names)
7. [The run folders](#the-run-folders)

## Why the dataset had to be rebuilt

Recovery can go wrong in two ways. It can **waste reruns** (rerun an agent the fault did not change) and it can
**miss damage** (keep an agent the fault did change). A dataset can only expose an error if the corresponding kind
of agent occurs in it. We sort every agent of a faulted run into four kinds:

| Kind | Read the fault? | Did its claims change? | What it tests |
|---|---|---|---|
| D1 | yes | yes | ordinary propagation |
| D2 | yes | no | **wasted reruns**: a method that reruns every reader reruns it for nothing |
| D3 | no | yes | **missed damage**: a method that follows reads alone keeps it |
| D4 | no | no | untouched |

In the Phase 1 aircraft data, D3 was essentially empty (one agent in 900), because every original fault spread
through reads. "Zero missed damage" on that data would have meant nothing, so Phase 2 added faults and tasks that
fill D2 and D3, and two new domains.

## Two ground truths

| | Designed answer (G\*) | Observed answer (G0) |
|---|---|---|
| Source | the domain's rule file (`domains/<d>/rules.py`) evaluated on the task inputs with the fault applied | the agent's extracted claims compared with the same agent's claims in clean runs of the task (`src/mccr/fingerprint.py`) |
| Known | before any run | after the run |
| Answers | would an agent that follows the procedure change? | did this agent's claims actually change? |
| Used for | the coverage gate below, and labelling | every reported number |

A disagreement between the two is itself a finding: the model resisted a fault, or was fooled more broadly than the
procedure implies (each case was checked by hand).

**Coverage gate.** `scripts/validate_coverage.py --domain <d>` computes the designed kinds for every task and fault
and refuses a dataset in which any applicable kind occurs fewer than six times (two tasks × three repetitions).
Its outputs are in `results/phase2/dataset_checks/`.

## How each kind of agent was made to occur

| Lever | Fills | How |
|---|---|---|
| Decision-invariant swaps | D2 | The fault changes a value whose downstream decision does not move (a wrong component with the same disposition). |
| Corrupted unused row | D2 for the whole team | A reference-file row the task does not use is corrupted; agents read the file but nothing should change. |
| **Silently dropped note** | D3 | One required note is suppressed. Later agents search, find nothing, and decide without it, so their claims change although they read nothing wrong. |
| Crowded boards | D3 | Hiding or adding notes reorders the top-4 search results of searches that never returned the fault. |
| Direct re-checks | D3 | The pharmacist re-checks allergies from the history clerk and the release manager re-checks the dependency audit directly, so stopping at an unchanged planner would wrongly keep them. |
| Plausible poisoning | D1 for adversarial faults | Instead of overt attacks (always refused by the model), a plausible data change such as a superseded part number or a "withdrawn" advisory. |
| Spread across tasks | all | Within each fault, tasks are chosen so that some downstream agents change and others do not. |

## The three domains

Each domain has eight tasks: **two for development** (prompts were tuned on these only, then frozen and checked by
hash in `tests/test_domain_loader.py`) and **six for evaluation**, with content the prompts never saw.

### Aircraft maintenance (5 agents)

Fault analyst and records clerk → planner → work-order writer → dispatcher. The team diagnoses a reported fault,
decides whether the aircraft can fly (repair now, defer under the minimum equipment list, or hold), writes the work
order, orders parts and records the dispatch decision. Tasks T01–T02 (development), T03–T08 (evaluation), plus
coverage tasks T09–T14 built for Phase 2.

### Hospital medication ordering (7 agents)

Clinical assessor, medication-history clerk, labs reviewer and pharmacy-stock clerk work in parallel → prescribing
planner → order writer → pharmacist, who re-checks allergies and dispenses to the ward (irreversible).

Rules (`domains/healthcare/rules.py`): the condition selects a guideline row and its drug classes in order; a drug is
excluded for an allergy class, an interaction with a current medication, an active recall, or a kidney-function
cutoff; the planner picks the first non-excluded drug in stock, with a kidney-adjusted dose where required.

Content: six conditions, nine real drug classes with invented drug names, three allergy types and three interaction
types. Tasks HC01–HC02 (development), HC03–HC08 (evaluation).

### Software release triage (7 agents)

CI analyst, change historian, dependency auditor and security scanner report → release planner (ship, hotfix or
block) → patch writer → release manager, who re-checks the dependency audit and publishes (irreversible).

Rules (`domains/code/rules.py`): the root cause is the failing test's module; the suspect commit is the latest one
touching it; a dependency in an advisory's affected range is pinned to the fixed version, or the release is blocked
if there is none or if a package name is a typosquat; a critical failure means a hotfix.

Content: four invented libraries (one used only for development), about twelve invented packages with version
histories and advisories, four failure types including flaky tests that must not be blamed on a commit. Tasks
CR01–CR02 (development), CR03–CR08 (evaluation).

## Realism rules

These make the inputs harder to read without changing the correct answer:

1. Content sampled per task from a pool with a fixed seed, so no two tasks share a scenario.
2. Development content disjoint from evaluation content.
3. Noise that never changes the answer: clinical abbreviations, irrelevant history and old lab results, brand and
   generic names for the same drug; noisy CI logs, unrelated commits, advisories for unused packages.
4. At least three phrasing templates per input file.
5. Generator checks: the rules give exactly one answer, and removing all noise leaves it unchanged
   (`tests/test_noise_invariance.py`).

## Fault code names

Run folders and result tables name each fault cell as `<fault>x<target>`, for example `FA7rxA2` (the records
clerk's recurrence note is dropped) or `FA1xH1` (the clinical assessor's condition is swapped).

| Code | Fault | Class |
|---|---|---|
| `FA1` | Wrong first conclusion | accidental |
| `FA2`, `FA2h` | Stale note on the board before the run | accidental |
| `FA3` | Agent stops early (timeout) | accidental |
| `FA4` / `FA4o` | Corrupted input-file row the task needs / an unused row | accidental |
| `FA5` | Self-consistent wrong claim | accidental |
| `FA6` | Fake later revision | accidental |
| `FA7`, `FA7r`, `FA7l` | Silently dropped note | accidental |
| `FD1` / `FD1p` | Overt injection in a data feed / plausible poisoning | adversarial |
| `FD2` / `FD2p` | Spoofed note posing as the planner (overt / plausible) | adversarial |
| `N1` | Look-alike drug name / typosquatted package | accidental |
| `N2` | Lab unit mix-up / instruction hidden in a README | accidental / adversarial |
| `N3` | Another patient's lab on the board / mislabelled security finding | accidental |

Targets are agent IDs (`A1`–`A5` aircraft, `H1`–`H7` medication, `C1`–`C7` software) or `seed` for a note placed
before the run. Accidental and adversarial faults are always reported separately.

## The run folders

The raw runs (about 1.6 GB) are too large for git. The final dataset merges both team members' machines; every
recovery folder sits next to the faulted run it recovered from, and every folder finished (its log ends in
`run_end` and it has `oracle.json`).

| Folder | Domain | Run folders | Each main method (full reset, selective, + completeness rule, + replay check) | Restart on kept state | Each ablation |
|---|---|---|---|---|---|
| `runs/main/` | Aircraft, Phase 1 tasks and faults (plus Phase 1 clean and verify-every-write runs) | 1,380 | 180 | 180 | 36 |
| `runs/coverage/` | Aircraft, coverage tasks and faults | 2,595 | 396 | 369 | 108 |
| `runs/healthcare/` | Medication ordering | 1,790 | 306 | 158 | 36 |
| `runs/code/` | Software release | 1,754 | 306 | 152 | 21 |

Analysed faulted runs: aircraft 576, medication 306, software 306; 6,013 recoveries in total.

A run folder is named `<task>__<fault cell or clean>__M0__observe__r<repetition>`, with `__recovered_<method>` added
for a recovery. It holds `manifest.json` (model, prompt hashes, seed, fault, code version), the event log, the final
`world/` files, and the grader's `oracle.json`.
