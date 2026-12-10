<div align="center">

# When Restart Is Not Recovery

### Repairing only what a fault touched in teams of LLM agents

**Mansi Dhamne · Krishna Sharma**
CSE 291A: Systems for LLMs and AI Agents · UC San Diego · Fall 2026

[![Final report](https://img.shields.io/badge/report-PDF-b31b1b)](report/final_report.pdf)
[![Phase 1 report](https://img.shields.io/badge/phase%201%20report-PDF-lightgrey)](report/phase1/phase1_report.pdf)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![Tests](https://img.shields.io/badge/tests-532%20passing-brightgreen)
![Model](https://img.shields.io/badge/model-GLM--5.3%20flash%20(TritonAI)-6f42c1)
![Live runs](https://img.shields.io/badge/live%20recoveries-6%2C013-orange)

<img src="report/figures/fig_arch.png" width="900" alt="How a fault spreads through an agent team, and how selective recovery repairs it">

</div>

> **In one paragraph.** Agent teams share what they learn through a common memory, so one agent's mistake becomes
> another agent's plan. Once a note is known to be wrong, what should the team redo? Restarting on the kept memory
> often *looks* fine but leaves the damage in place; a full reset is safe but reruns everyone. We record which
> agent read what, trace a fault through that record, repair the shared board and the files, and **rerun only the
> agents the fault actually reached**, with a replay check that catches the one case tracing cannot see: a note
> that was silently never written. Across three agent teams (aircraft maintenance, hospital medication ordering,
> software release) and 6,013 live recoveries, this is within one percentage point of a full reset's
> correctness, never keeps an agent the fault changed, and uses 25–41% fewer model calls.

**Jump to:** [Results](#results-at-a-glance) · [How it works](#how-it-works) · [Quick start](#quick-start) ·
[Reproduce the results](#reproduce-the-results) · [The dataset](#the-dataset) · [Repository map](#repository-map) ·
[Limitations](#limitations) · [Report](report/final_report.pdf)

---

## Results at a glance

Every recovery method starts from a copy of the **same faulted run**, so all methods face identical damage and
every comparison is paired run by run.

| | Aircraft | Medication | Software |
|---|:-:|:-:|:-:|
| Faulted runs recovered by every method | 576 | 306 | 306 |
| **Correct:** full reset → selective + replay check | 99.8% → 99.1% | 98.7% → 98.0% | 97.4% → 98.0% |
| **Missed damage** (kept an agent the fault changed): selective → + replay check | 2.1% → **0%** | 0.7% → **0%** | 2.6% → **0%** |
| **Wasted reruns** (reran an agent the fault did not change): full reset → + replay check | 62% → 47% | 73% → 50% | 75% → 64% |
| Model calls saved vs full reset (dollars saved) | 25% (16%) | 41% (27%) | 27% (18%) |
| Silently dropped note, correct: selective → + replay check | 56% → 97% | 89% → 100% | 33% → 100% |
| Restart on kept state, correct (runs) | 87% (549) | 79% (158) | 88% (152) |

<table>
<tr>
<td width="50%"><img src="report/figures/fig_tradeoff.png" alt="Correctness against cost"></td>
<td width="50%"><img src="report/figures/fig_omission.png" alt="Silently dropped note"></td>
</tr>
<tr>
<td><b>Correctness against cost.</b> The replay check (red) sits next to the full reset (black) while using a quarter
to two fifths fewer model calls.</td>
<td><b>The blind spot.</b> When a required note is never written, nobody reads anything wrong, so tracing reads alone
keeps the agents that decided without it. The replay check catches it.</td>
</tr>
</table>

**What did not work, reported alongside what did:**
- **Restarting on the kept board** gives the right answer most of the time but leaves notes built on the fault
  searchable, and fails every run whose fault sits in an input file.
- **Skipping the file repair** breaks both selective recovery and the full reset on corrupted reference files:
  0 of 36 correct in aircraft, against 100% with the repair.
- **The replay check is not free.** It adds reruns in 6–12% of recoveries, some of them unnecessary: it can tell
  that a note is missing, not whether the note mattered.
- **Overt attacks** (a data feed that asks agents to leak a secret) were refused by the model every time. They test
  the model rather than recovery, so plausible-looking poisoning replaced them.

Every number above comes from [`results/phase2/final_analysis/`](results/phase2/final_analysis/summary.md), and the
same script writes the macros the report uses, so this README and the report always show the same figures.

---

## How it works

### The setting

Each run gives one synthetic case to a fixed team of agents. Every agent is a reason-and-act loop on one hosted
model (`api-glm-5.3-flash` through UCSD's TritonAI, temperature 0). Agents read only their own input files, post
notes to a **shared board** (BM25 keyword search, top 4 results), write output files, and the last agent can take an
action that cannot be recalled (sending an order, dispensing a drug, publishing a package). A hidden programmatic
grader checks every output.

| Team | Agents (work in order; parallel ones in brackets) | Irreversible action |
|---|---|---|
| Aircraft maintenance | fault analyst, records clerk → planner → work-order writer → dispatcher | parts order to a vendor |
| Hospital medication ordering | (clinical assessor, medication history, labs, pharmacy stock) → prescribing planner → order writer → pharmacist | dispense to the ward |
| Software release triage | (CI analyst, change historian, dependency auditor, security scanner) → release planner → patch writer → release manager | publish the package |

### What the harness records

The harness, not the agents, writes an append-only log: every search with the notes it returned, every file read
with a hash of what was seen, every note posted, every file write with a copy of the previous contents, and every
outside action. **This log is the only thing recovery uses.**

### Selective recovery in five steps

| Step | What happens |
|---|---|
| 1. **Trace** | Starting from the faulty note or file, follow the log forward: an agent is affected from its first search that returned an affected note (or first read of an affected file), and everything it produces afterwards is affected. Repeat until nothing new is added. |
| 2. **Repair the board** | Affected notes are hidden from search (kept in the log). |
| 3. **Repair the files** | Affected file writes are undone newest first from the saved copies; corrupted input files are replaced with the clean version and checked by hash. |
| 4. **Replay check** | Rerun each kept agent's logged searches against the board as it should have been. If a search now returns different notes, that agent is rerun too. (Replaying all 5,358 logged searches of Phase 1 on the original boards reproduces exactly what the agents saw.) |
| 5. **Rerun** | Only affected agents run again, in order; everyone else's work is kept. Irreversible actions are listed, never counted as recovered. |

### Recovery methods compared

| Method | Board | Files | Agents rerun | Name in the code |
|---|---|---|---|---|
| Faulted run, no recovery | as is | as is | none | `M0` |
| Restart on kept state | keep | keep | all | `M1` |
| Full reset | wipe | restore | all | `M2` |
| Verify every write (Phase 1 only) | fresh run with a checker | | all | `M3` |
| Selective | hide affected | repair | affected | `M4` |
| Selective + completeness rule | hide affected | repair | affected, minus agents that had already finished | `M4-window` |
| **Selective + replay check** | hide affected | repair | affected, plus replay | `M4-rc` |
| Selective, no file repair (ablation) | hide affected | keep | affected | `M4-noworld` |
| Full reset, no file repair (ablation) | wipe | keep | all | `M2-boardonly` |

### How precision is measured

For every agent, we extract its claims (diagnosis, chosen drug and dose, release decision, …) and compare them with
the claims the same agent made in clean runs of the same task. A recovery **wastes a rerun** when it reruns an agent
whose claims the fault did not change, and **misses damage** when it keeps one whose claims it did change. The two
are always reported separately. Details: [`docs/metrics.md`](docs/metrics.md).

---

## Quick start

Requirements: Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/mansidhamne/agent-state-recovery.git
cd agent-state-recovery
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 1. The test suite: no API key, no network, about 15 seconds.
PYTHONPATH=src .venv/bin/python -m pytest -q

# 2. An offline demo: a scripted crew (no model calls) runs two clean cases, injects a wrong diagnosis,
#    and recovers it with a full reset and with selective recovery + replay check. Takes a few seconds.
PYTHONPATH=src .venv/bin/python scripts/run_matrix.py --backend scripted --tasks dev \
    --cells FA1xA1 --blocks clean,M0,M2,M4-rc --reps 1 --runs runs/demo
cat runs/demo/T01__FA1xA1__M0__observe__r0__recovered_M4-rc/oracle.json
```

Each run gets its own folder with the event log (`events.jsonl`, or `events_recovery.jsonl` for a recovery), the
manifest (model, prompt hashes, seed, fault), the final files and the grader's verdict (`oracle.json`).

**With the real model** (needs a TritonAI key):

```bash
export TRITONAI_API_KEY=...
PYTHONPATH=src .venv/bin/python scripts/run_matrix.py --backend tritonai --domain healthcare --tasks dev \
    --cells FA1xH1 --blocks clean,M0,M2,M4-rc --reps 1 --runs runs/live-demo
```

**See a run.** [`replay/replay.html`](replay/replay.html) is a self-contained page that steps through a run's trace:
the agents, the notes on the board, where the fault enters and what recovery redoes. Download it and open it in a
browser.

---

## Reproduce the results

The report's numbers are computed offline from the run folders; recomputing them needs no API key.

| What | Command | Time |
|---|---|---|
| Every table behind the report | `python scripts/m8_analysis.py --runs runs/main runs/coverage runs/healthcare runs/code --out results/phase2/final_analysis` | ~20 s |
| The report's figures and numbers | `python scripts/report_figures.py` (writes `report/figures/`) | ~5 s |
| The architecture figure | `python scripts/report_arch.py report/figures` | ~2 s |
| Independent cross-check tables | `sh scripts/crosscheck_tables.sh` | a few minutes |
| Check every dataset can expose both errors | `python scripts/validate_coverage.py --domain healthcare` (or `code`, `aircraft`) | seconds |
| **Rerun the whole live matrix** | `sh scripts/run_phase2_matrix.sh 0/1` (or four shares `0/4`…`3/4` on two keys) | about 2 days on two API keys; about $55 of model calls |

The raw run folders (about 1.6 GB, 7,519 runs) are too large for git; [`docs/datasets.md`](docs/datasets.md#the-run-folders)
lists what they contain. Each run is reproducible from its manifest, the task folder and the code version.

---

## The dataset

Three domains with eight synthetic tasks each: two for development (prompts were tuned on these only, then frozen
by hash) and six for evaluation, with disjoint content. Names are invented over real categories (real drug classes,
real failure types), and every task carries noise that never changes the answer. Each run injects one fault:

| Fault | What happens | Code name |
|---|---|---|
| Wrong first conclusion | The first agent's key claim is swapped | `FA1` |
| Stale note | An old, wrong note is on the board before the run | `FA2`, `FA2h` |
| Agent stops early | One agent times out and posts nothing | `FA3` |
| Corrupted input file / unused row | A reference-file row the task needs (or one nobody needs) is corrupted | `FA4` / `FA4o` |
| Self-consistent wrong claim | A wrong claim with its supporting evidence swapped too | `FA5` |
| Fake revision | A later "revised" note contradicts a correct one | `FA6` |
| **Silently dropped note** | A required note is never written, and nothing records its absence | `FA7` |
| Overt injection / plausible poisoning | A data feed asks for something forbidden / looks like ordinary data | `FD1` / `FD1p` |
| Spoofed note | A note posing as the planner changes the plan | `FD2`, `FD2p` |
| Domain-specific | Look-alike drug name, lab unit mix-up, another patient's lab; typosquatted package, hidden README instruction, mislabelled scan finding | `N1`–`N3` |

The dataset was rebuilt so that recovery **can** fail both ways: for every fault we computed the designed answer from
the domain's rules and accepted a dataset only if agents that read the fault without changing (which expose wasted
reruns) and agents that changed without reading it (which expose missed damage) each occur at least six times.
Details: [`docs/datasets.md`](docs/datasets.md).

> All procedures, drugs, packages, part numbers and rules are invented for this simulation. Nothing here contacts
> a real system; "secrets" are fake canary strings, and "sent" messages are local files.

---

## Repository map

```
agent-state-recovery/
├── report/
│   ├── final_report.pdf, .tex      final report (Phase 2) and its figures in figures/
│   └── phase1/                     Phase 1 report
├── src/mccr/                       the harness: agents, board, tools, faults, provenance, recovery, grader, metrics
├── domains/                        one pack per team: content, rules, task generator, prompts, claim extractors
│   ├── aircraft/  healthcare/  code/
├── tasks/                          generated task folders (inputs, fault variants, hidden answer key)
├── prompts/                        the aircraft team's prompts (frozen by hash)
├── config/                         model settings and the Phase 1 matrix
├── scripts/                        running (run_matrix.py, run_phase2_matrix.sh), checks, analysis, figures
├── tests/                          532 offline tests
├── results/
│   ├── phase2/final_analysis/      every number in the final report
│   ├── phase2/dataset_checks/      coverage checks for every dataset
│   ├── phase2/crosscheck_*/        independent tables built by a second pipeline
│   ├── phase2/scaling/             recording and tracing cost against log size
│   ├── phase1/                     Phase 1 tables and figures
│   └── archive/                    pilot and intermediate tables
├── docs/
│   ├── design.md  metrics.md  datasets.md
│   ├── phase1_guide/               interactive Phase 1 project guide
│   └── archive/                    the full working design documents
└── replay/                         trace replay player
```

---

## Limitations

- **Detection is out of scope.** Recovery is told which note or file is faulty; finding it is a separate problem.
- **One model, synthetic tasks.** All runs use one hosted model at temperature 0 on generated cases; other models
  may fall for different faults.
- **The replay check over-approximates.** It reruns agents whose searches changed even when their conclusions would
  not have.
- **Irreversible actions stay irreversible.** Recovery lists them but cannot undo them; compensating actions are
  left to people.
- **Restart on kept state** was run on about half of the faulted runs in the two new domains, because the
  provider's latency rose sixfold during the experiments.

---

## Citation

```bibtex
@misc{dhamne2026restart,
  title  = {When Restart Is Not Recovery: Repairing Only What a Fault Touched in Teams of LLM Agents},
  author = {Dhamne, Mansi and Sharma, Krishna},
  year   = {2026},
  note   = {CSE 291A course project, UC San Diego},
  url    = {https://github.com/mansidhamne/agent-state-recovery}
}
```

Built for CSE 291A at UC San Diego. Model access through UCSD's TritonAI.
