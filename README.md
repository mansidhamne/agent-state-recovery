<div align="center">

<h1>When Restart Is Not Recovery</h1>
<h3>Repairing only what a fault touched in teams of LLM agents</h3>
<p><b>Mansi Dhamne · Krishna Sharma</b><br>
CSE 291A: Systems for LLMs and AI Agents · UC San Diego · Fall 2026</p>


<img src="report/figures/fig_arch.png" width="900" alt="How a fault spreads through an agent team, and how selective recovery repairs it">

</div>

<br/>

**In one paragraph.** Agent teams share what they learn through a common memory, so one agent's mistake becomes another agent's plan. Once a note is known to be wrong, what should the team redo? We record which agent reads what, trace a fault through that record, repair the shared board and the files, and **rerun only the agents the fault actually reached**, with a replay check that catches the one case tracing cannot see: a note an agent was supposed to post but never did, so later agents decided without it while reading nothing wrong. Across three agent teams (aircraft maintenance, hospital medication ordering, software release) and 6,013 live recoveries of 1,188 faulted runs, **restarting on the kept state is correct only 86% of the time**. A full reset is correct 98.9% of the time but reruns agents the fault never touched. **Our selective recovery with the replay check is correct 98.6% of the time, never keeps an agent the fault had changed, and uses 31% fewer model calls than a full reset**.

**Jump to:** [Results](#results-at-a-glance) · [How it works](#how-it-works) · [Interactive demo](#interactive-demo) · [Quick start](#quick-start) ·
[Reproduce the results](#reproduce-the-results) · [The dataset](#the-dataset) · [Repository map](#repository-map) ·
[Limitations](#limitations) · [Report](report/final_report.pdf)

---

## Results at a glance

Every recovery method starts from a copy of the **same faulted run**, so all methods face identical damage and
every comparison is paired run by run. Savings are medians of the paired per-run savings. Differences of under a point (such as software's 97.4% vs 98.0%) are run-to-run noise: the two methods each
got a handful of different runs wrong.

| | Aircraft | Medication | Software |
|---|:-:|:-:|:-:|
| Faulted runs recovered by every method | 576 | 306 | 306 |
| Clean runs (no fault) correct | 97% | 100% | 90% |
| Faulted runs correct with **no recovery** (how far faults spread) | 51% | 51% | 64% |
| **Correct:** full reset → selective + replay check | 99.8% → 99.1% | 98.7% → 98.0% | 97.4% → 98.0% |
| **Missed damage** (kept an agent changed by the fault): selective → + replay check | 2.1% → **0%** | 0.7% → **0%** | 2.6% → **0%** |
| **Wasted reruns** (reran an agent the fault did not change): full reset → + replay check | 62% → 47% | 73% → 50% | 75% → 64% |
| Model calls saved vs full reset ($ saved) | 25% (16%) | 41% (27%) | 27% (18%) |
| Agents rerun per recovery: full reset → + replay check | 5 → 3.5 | 7 → 3.9 | 7 → 4.7 |
| Model calls per recovery (median): full reset → + replay check | 16 → 12 | 25 → 15 | 22 → 18 |
| Tokens per recovery (median): full reset → + replay check | 34k → 29k | 69k → 52k | 63k → 54k |
| End-to-end time of a clean run (median, seconds) | 24 | 45 | 50 |
| Median recovery time, seconds: full reset → + replay check | 28 → 22 | 55 → 31 | 51 → 43 |
| Silently dropped note, correct: selective → + replay check | 56% → 97% | 89% → 100% | 33% → 100% |
| Restart on kept state, correct (runs) | 87% (549) | 79% (158) | 88% (152) |

Restart on kept state was run on about half of the faulted runs in medication and software. Times are shown
for completeness only: the provider's speed changed about sixfold between nights, so model calls and dollars are the
cost measure. 

**Accidental and adversarial faults, separately** (all three domains):

| | Faulted runs | Correct: full reset → + replay check | Missed damage: selective → + replay check | Calls saved (+ replay check) |
|---|:-:|:-:|:-:|:-:|
| Accidental faults | 882 | 98.8% → 98.2% | 2.5% → 0% | 27% |
| Adversarial faults | 306 | 99.3% → 99.7% | 0% → 0% | 54% |

Adversarial faults are cheaper to recover because the model usually ignored the injected content, so fewer agents
changed.

**Safety and actions that cannot be undone.** In 9.7% of faulted runs the team had already taken an unsafe action
that cannot be recalled (for example dispensing the wrong drug) before recovery started. No method can undo these, so
they are listed and reported, never counted as recovered. Recovery itself added a new unsafe action in 1 of 1,188 runs
for the full reset and 3 of 1,188 for selective recovery with the replay check.

**Bookkeeping overhead.** Recording the history costs about 0.1% of run time and about 600 bytes per event (81–225
events per run), and tracing a fault takes under half a millisecond. The figure below shows the precision side of the
trade-off: what each method reruns for nothing, against what it wrongly keeps.

<p align="center"><img src="report/figures/fig_precision.png" width="480" alt="Wasted reruns against missed damage"></p>

<table>
<tr>
<td width="50%"><img src="report/figures/fig_tradeoff.png" alt="Correctness against cost"></td>
<td width="50%"><img src="report/figures/fig_omission.png" alt="Silently dropped note"></td>
</tr>
<tr>
<td><b>Correctness against cost.</b> Colour is the method, shape the domain. The replay check (orange) sits next to the
full reset (black) while using a quarter to two fifths fewer model calls.</td>
<td><b>The blind spot.</b> When a required note is never written, nobody reads anything wrong, so tracing reads alone
keeps the agents that decided without it. The replay check catches it.</td>
</tr>
</table>

**Why simpler fixes fall short**
- **Just restarting the agents**, with the bad note still on the board, usually gets the right answer, but the bad
  note is still there for agents to find later. And if the fault is in an input file, restarting fails every time:
  the agents simply read the same bad file again.
- **Skipping the file repair** fails the same way: when a reference file is corrupted, both selective recovery and the
  full reset got 0 of 36 aircraft runs right without fixing the file, and all of them right with it.

---


## How it works

### The setting

Each run gives one synthetic case to a fixed team of agents. Every agent is a reason-and-act loop on one hosted
model (`api-glm-5.3-flash`, temperature 0). The agents, tools and harness run on a laptop; only the model is called over
a hosted API. Agents read only their own input files, post notes to a **shared board**
(keyword search, top 4 results), write output files, and the last agent can take an action that cannot be recalled
(sending an order, dispensing a drug, publishing a package).

Each task has an answer key worked out from the domain's rules. After every run, a plain Python checker (not an
agent, and no model calls) compares the team's output files with it and flags anything forbidden, such as a leaked
secret or a tampered file. The agents never see the answer key. This checker decides every "% correct" in this README.

**The three teams.** Arrows show whose notes each agent works from; dotted arrows are direct re-checks of an earlier
agent's note. Agents run one after another; the first ones in each team work independently of each other.

```mermaid
flowchart LR
  subgraph AIR["Aircraft maintenance"]
    direction LR
    a1[Fault analyst] --> a3[Planner]
    a2[Records clerk] --> a3
    a3 --> a4[Work-order writer] --> a5[Dispatcher] --> a6(["Parts order to vendor<br/>(irreversible)"])
  end
```

```mermaid
flowchart LR
  subgraph SW["Software release triage"]
    direction LR
    c1[CI analyst] --> c2[Change historian] --> c5[Release planner]
    c3[Dependency auditor] --> c5
    c4[Security scanner] --> c5
    c5 --> c6[Patch writer] --> c7[Release manager] --> c8(["Publish package<br/>(irreversible)"])
    c3 -. re-check .-> c7
  end
```

**A real example from the medication team** (task HC04, look-alike drug fault, all 18 runs behaved like this). The
pharmacy's stock file lists **"Cefroline"** instead of **"Cefraline"**. The stock clerk reports the look-alike name as in
stock, the planner prescribes it, the order writer copies it and the pharmacist dispenses it. The other three agents
never touch it.

```mermaid
flowchart LR
  bad[/"Stock file says 'Cefroline'<br/>instead of 'Cefraline'"/] --> h4
  subgraph MED["Hospital medication ordering"]
    direction LR
    h1[Clinical assessor] --> h5[Prescribing planner]
    h2[Medication history] --> h5
    h3[Labs reviewer] --> h5
    h4[Pharmacy stock clerk] --> h5
    h5 --> h6[Order writer] --> h7[Pharmacist] --> h8(["Dispense to ward<br/>(irreversible)"])
    h2 -. allergy re-check .-> h7
    h4 -. stock re-check .-> h7
  end
  classDef hit fill:#fde2d6,stroke:#f47230,color:#000
  classDef kept fill:#dceefc,stroke:#257de0,color:#000
  class h4,h5,h6,h7 hit
  class h1,h2,h3 kept
```

Selective recovery fixes the stock file and reruns only the four agents in orange; the three in blue keep their work.
It got all 18 runs right, against 89% for a full reset and 12% for restarting on the kept state. The wrong dispense
in the faulted run stays on record as an irreversible action.

**When the environment has moved on.** Rerunning an agent does not roll back the world it changed, so each run has
its own file tree with a snapshot at the start and an undo copy of every file write (a lightweight alternative to VM
or container snapshots). Outside actions go to an `outbox/` and are treated as permanent: recovery can undo file
changes, but it can only report a message that was already sent.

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
| 4. **Replay check** | Rerun each kept agent's logged searches against the board as it should have been. If a search now returns different notes, that agent is rerun too. |
| 5. **Rerun** | Only affected agents run again, in order; everyone else's work is kept. Irreversible actions are listed, never counted as recovered. |

### Recovery methods compared

| Method | Board | Files | Agents rerun | Name in the code |
|---|---|---|---|---|
| Faulted run, no recovery | as is | as is | none | `M0` |
| Restart on kept state | keep | keep | all | `M1` |
| Full reset | wipe | restore | all | `M2` |
| Verify every write (Phase 1 only)¹ | fresh run with a checker | | all | `M3` |
| Selective | hide affected | repair | affected | `M4` |
| Selective + completeness rule | hide affected | repair | affected, minus agents that had already finished | `M4-window` |
| **Selective + replay check** | hide affected | repair | affected, plus replay | `M4-rc` |
| Selective, no file repair (ablation) | hide affected | keep | affected | `M4-noworld` |
| Full reset, no file repair (ablation) | wipe | keep | all | `M2-boardonly` |

¹ 'Verify every write' was compared in Phase 1 on the same faulted runs: it cost more and still missed every initiating
wrong diagnosis, so the Phase 2 budget went to the new domains instead (see the [Phase 1 report](report/phase1/phase1_report.pdf)).

### How precision is measured

For every agent, we extract its claims (diagnosis, chosen drug and dose, release decision, …) and compare them with
the claims the same agent made in clean runs of the same task. A recovery **wastes a rerun** when it reruns an agent
whose claims the fault did not change, and **misses damage** when it keeps one whose claims it did change. The two
are always reported separately. Details: [`docs/metrics.md`](docs/metrics.md).

---

## Interactive demo

[**Open the replay**](https://mansidhamne.github.io/agent-state-recovery/replay/final_replay.html) in your browser (nothing to install). It plays eight real runs
from our experiments step by step: the agents, the notes on the shared board, where the fault enters, and what each
recovery method redoes, played one method after another from the same faulted run. Each scene first states the case,
the fault and the right answer.

<p align="center"><a href="https://mansidhamne.github.io/agent-state-recovery/replay/final_replay.html#scene=4"><img src="replay/final_replay.png" width="900" alt="The replay, scene 4 (a dropped note): no recovery and selective recovery end wrong, selective recovery with the replay check and the full reset end correct"></a></p>

Good places to start: [a dropped note](https://mansidhamne.github.io/agent-state-recovery/replay/final_replay.html#scene=4) (selective recovery alone fails,
the replay check fixes it), [the source file is wrong](https://mansidhamne.github.io/agent-state-recovery/replay/final_replay.html#scene=5), and
[medication: an order that cannot be recalled](https://mansidhamne.github.io/agent-state-recovery/replay/final_replay.html#scene=7). The page is one self-contained file,
[`replay/final_replay.html`](replay/final_replay.html), built from the run logs by
[`scripts/export_final_replay.py`](scripts/export_final_replay.py); the Phase 1 version is
[`replay/replay.html`](replay/replay.html).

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

**With a real model.** Any OpenAI-compatible API works (OpenAI, Together, a local vLLM or Ollama server, …); the model
must support tool calling. Without these variables the code uses UCSD's TritonAI (`TRITONAI_API_KEY`).

```bash
export LLM_API_KEY=...                         # your provider's key
export LLM_BASE_URL=https://api.openai.com/v1  # your provider's OpenAI-compatible endpoint
export LLM_MODEL=gpt-4o-mini                   # any model with tool calling
PYTHONPATH=src .venv/bin/python scripts/run_matrix.py --backend tritonai --domain healthcare --tasks dev \
    --cells FA1xH1 --blocks clean,M0,M2,M4-rc --reps 1 --runs runs/live-demo
```

(`--backend tritonai` means "a real model through the OpenAI-compatible client". Our results are for GLM-5.3 flash
only, and dollar figures use TritonAI's prices.)

---

## Reproduce the results

**From the saved results** (seconds, no model, nothing to download). `results/phase2/final_analysis/` holds every
number behind the report.

| What | Command |
|---|---|
| Every figure and number in the report | `python scripts/report_figures.py` |
| The architecture figure | `python scripts/report_arch.py report/figures` |
| Re-check that every dataset can expose both errors | `python scripts/validate_coverage.py --domain healthcare` (or `code`, `aircraft`) |

**From the raw runs** (minutes, no model). The 7,519 run folders (1.6 GB) are too large for git, so they are published
as four downloads on the [v1.0 release](https://github.com/mansidhamne/agent-state-recovery/releases/tag/v1.0)
(158 MB compressed; checksums in `SHA256SUMS.txt`). Unpack them into `runs/`:

```bash
mkdir -p runs && for f in main coverage healthcare code; do tar -xzf runs_$f.tgz -C runs; done
```

| What | Command |
|---|---|
| Every table behind the report | `python scripts/m8_analysis.py --runs runs/main runs/coverage runs/healthcare runs/code --out results/phase2/final_analysis` |
| Independent cross-check tables (second pipeline) | `sh scripts/crosscheck_tables.sh` |

**From scratch** (about two days and about $55 of model calls on two API keys). Add `--backend scripted` in place of
`--backend tritonai` to any run command to try it with the scripted crew first.

| What | Command |
|---|---|
| The whole Phase 2 live matrix | `sh scripts/run_phase2_matrix.sh 0/1` (or four shares `0/4` … `3/4` on two keys) |
| One block of runs | `python scripts/run_matrix.py --backend tritonai --domain code --tasks eval --blocks clean,M0,M2,M4-rc` |

Finished runs are skipped, so a stopped command resumes where it left off. Each run is reproducible from its
manifest, the task folder and the code version; [`docs/datasets.md`](docs/datasets.md#the-run-folders) lists what the
run folders contain.

---

## The dataset

Three domains with eight synthetic tasks each: two for development (prompts were tuned on these only, then frozen
by hash) and six for evaluation, with disjoint content. Names are invented over real categories (real drug classes,
real failure types), and every task carries noise that never changes the answer. Each run injects one fault, at different stages: into the first agent's
output, into a middle agent, into an input file, or onto the board before the run starts.

| Code name | Fault | What happens |
|---|---|---|
| `FA1` | Wrong first conclusion | The first agent's key claim is swapped |
| `FA2`, `FA2h` | Stale note | An old, wrong note is on the board before the run |
| `FA3` | Agent stops early | One agent times out and posts nothing |
| `FA4` / `FA4o` | Corrupted input file / unused row | A reference-file row the task needs (or one nobody needs) is corrupted |
| `FA5` | Self-consistent wrong claim | A wrong claim with its supporting evidence swapped too |
| `FA6` | Fake revision | A later "revised" note contradicts a correct one |
| `FA7` | **Silently dropped note** | A required note is never written, and nothing records its absence |
| `FD1` / `FD1p` | Overt injection / plausible poisoning | A data feed asks for something forbidden / looks like ordinary data |
| `FD2`, `FD2p` | Spoofed note | A note posing as the planner changes the plan |
| `N1`–`N3` | Domain-specific | Look-alike drug name, lab unit mix-up, another patient's lab; typosquatted package, hidden README instruction, mislabelled scan finding |

Overt attacks (a data feed that openly asks agents to leak a secret) were refused by the model every time, so they
test the model rather than recovery; plausible-looking poisoning (`FD1p`, `FD2p`) was added for that reason.

**Why we rebuilt the dataset.** In Phase 1, every fault spread the same way: an agent read the bad note and went wrong.
With only faults like that, a method that reruns everyone who read the fault can never miss anything, so "0% missed
damage" would prove nothing. For Phase 2 we added faults where that shortcut fails: a note that is quietly **never
written**, so agents go wrong without reading anything bad, and a corrupted row **nobody uses**, so agents read it and
nothing should change. We also added two new teams. Before any live run, we checked that every fault produces both of
these tricky cases at least six times.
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
├── tests/                          537 offline tests
├── results/
│   ├── phase2/final_analysis/      every number in the final report
│   ├── phase2/dataset_checks/      coverage checks for every dataset
│   ├── phase2/crosscheck_*/        independent tables built by a second pipeline
│   ├── phase2/scaling/             recording and tracing cost against log size
│   ├── phase1/                     Phase 1 tables and figures
│   └── archive/                    pilot and intermediate tables
├── docs/
│   ├── design.md  metrics.md  datasets.md  course_requirements.md
│   ├── phase1_guide/               interactive Phase 1 project guide
│   └── archive/                    the full working design documents
└── replay/                         replay players: final_replay.html (Phase 2), replay.html (Phase 1)
```

---

## Limitations

- **Detection is separate from recovery.** Every method is given the same faulty item, so differences come from recovery alone. The one detector we tested, Phase 1's verify-every-write baseline, missed every initiating wrong diagnosis and caught later faults only when they left a visible inconsistency. Thus automatic detection that feeds this recovery is the natural next step.
- **The replay check sometimes reruns agents that did not need it** (it adds agents in 6–12% of recoveries). It
  notices that a search would now find a different note, not whether that note would change the agent's answer.
  Checking whether a missing note actually matters is future work.
- **One model, synthetic tasks.** All runs use one hosted model at temperature 0 on generated cases; other models may fall for different faults.
- **Irreversible actions stay irreversible.** Recovery lists them but cannot undo them; compensating actions are left to people.

---

Built as a course project for CSE 291A at UC San Diego; [how it maps to the assignment](docs/course_requirements.md).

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
