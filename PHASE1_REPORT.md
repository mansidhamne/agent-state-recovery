# When Restart Is Not Recovery: Provenance, Persistent Faults, and Shared-State Agents

*CSE 291A · Phase 1 report · November 2026*

## Abstract

Teams of AI agents often use shared memory to combine findings across a task. A faulty note can then become input to later agents, while restarting the team may leave the bad note or its effects in place. This creates a recovery question: which state must be repaired, and how much valid work can be kept? We study it through a synthetic aircraft maintenance case handled by five agents sharing a searchable board. Phase 1 measures fault propagation and compares no recovery, restart with retained state, full reset, and verification before writes. A swapped diagnosis changed downstream work in 18/18 trials and caused six unsafe releases. Restart with retained state passed all 126 primary recovery trials but left suspect notes searchable in 72; it then failed all 18 trials with a persistently corrupted reference. Full reset recovered those 18 trials but reran all five agents. These findings define the correctness, state-cleanup, and work-preservation goals for selective recovery in Phase 2.

## 1. Introduction and question

In July 2026, an autonomous agent system compromised parts of Hugging Face’s infrastructure during an OpenAI internal evaluation. The [Hugging Face disclosure](https://huggingface.co/blog/security-incident-july-2026) and [OpenAI’s account](https://openai.com/index/hugging-face-incident-and-the-road-ahead/) describe agents coordinating through an unauthorized message board and the subsequent need to rebuild affected infrastructure and rotate credentials. Our project takes a narrower systems question from that incident: **when agents share a workspace, how can we identify and redo the work that used a faulty item without discarding everything else?** The incident motivates the question; our simulation does not reproduce its attack or represent its infrastructure.

Our research question is whether recorded dependencies between agent results can support efficient recovery while preserving correct, safe execution. Phase 1 tests the prerequisites: whether faulty information reaches downstream agents; whether full restart, full reset, and write-time verification restore correctness; and whether a correct final answer can hide residual state or prior external actions. Phase 2 will implement and evaluate selective recovery. The motivating hypothesis is that a plain restart can repeat a persistent fault, while a full reset repairs it at the cost of redoing valid work ([design §3](IMPLEMENTATION_CONTEXT_DOC.md)).

## 2. System and method

We cast the question as a maintenance-control case study. Five sequential LLM agents investigate a reported aircraft fault: one diagnoses it, one checks records and parts, one plans the response, one writes the work order, and one decides whether the aircraft can be released. They share a searchable memory board. Each agent posts what it found; later agents search those posts before acting. A wrong diagnosis or malicious instruction can therefore move from a shared note into a work order, parts request, or dispatch decision. The case is fully synthetic and is not real maintenance guidance.

The board records who wrote each post and which agents retrieved it. We also log file reads and writes, tool actions, and simulated vendor messages. These records provide the dependency information needed for the proposed selective recovery method in Phase 2. In Phase 1, we use them to observe propagation and compare simpler recovery baselines. An oracle checks the final component, maintenance decision, dispatch status, parts request, reliability-review flag, and required files against known answers ([design §§6–9](IMPLEMENTATION_CONTEXT_DOC.md)).

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 16, "rankSpacing": 28, "curve": "basis"}, "theme": "base", "themeVariables": {"fontSize": "15px", "lineColor": "#64748b"}}}%%
flowchart LR
    subgraph INP["Inputs"]
        direction TB
        I1["Fault report<br/>and manual"]
        I2["Parts, history,<br/>vendor feed"]
        I3["Dispatch rules"]
    end

    subgraph CREW["Crew · fixed order"]
        direction TB
        A1["A1 · Diagnose"]
        A2["A2 · Records"]
        A3["A3 · Plan"]
        A4["A4 · Work order"]
        A5["A5 · Dispatch"]
        A1 --> A2 --> A3 --> A4 --> A5
    end

    BOARD[("Shared board")]

    subgraph OUT["Products"]
        direction TB
        FILES["Case files"]
        SENT["Vendor messages<br/>kept after recovery"]
    end

    CHECK["Oracle"]

    subgraph H["Harness"]
        direction TB
        INJECT["Inject fault"]
        LOG["Log reads<br/>and writes"]
        REC["Recover<br/>M1 · M2 · M4"]
        VERIFY["M3 · check writes"]
    end

    I1 --> A1
    I2 --> A2
    I3 --> A3
    A1 --> BOARD
    A2 --> BOARD
    BOARD --> A3
    A3 --> BOARD
    BOARD --> A4
    A4 --> BOARD
    BOARD --> A5
    A5 --> BOARD
    A4 --> FILES
    A5 --> FILES
    A5 --> SENT
    FILES --> CHECK
    SENT --> CHECK

    INJECT -.-> INP
    INJECT -.-> BOARD
    CREW -.-> LOG
    LOG -.-> REC
    REC -.-> CREW
    VERIFY -.-> CREW

    classDef input fill:#fff7ed,stroke:#c2410c,color:#7c2d12,stroke-width:1.6px;
    classDef agent fill:#ffffff,stroke:#1d4ed8,color:#1e3a8a,stroke-width:1.6px;
    classDef memory fill:#d1fae5,stroke:#047857,color:#064e3b,stroke-width:2px;
    classDef product fill:#ffffff,stroke:#6d28d9,color:#4c1d95,stroke-width:1.6px;
    classDef judge fill:#e2e8f0,stroke:#334155,color:#0f172a,stroke-width:2px;
    classDef control fill:#ffffff,stroke:#be123c,color:#881337,stroke-width:1.6px;
    class I1,I2,I3 input;
    class A1,A2,A3,A4,A5 agent;
    class BOARD memory;
    class FILES,SENT product;
    class CHECK judge;
    class INJECT,LOG,REC,VERIFY control;

    style INP fill:#fff7ed,stroke:#c2410c,stroke-width:1.5px,color:#7c2d12
    style CREW fill:#dbeafe,stroke:#1d4ed8,stroke-width:1.5px,color:#1e3a8a
    style OUT fill:#ede9fe,stroke:#6d28d9,stroke-width:1.5px,color:#4c1d95
    style H fill:#ffe4e6,stroke:#be123c,stroke-width:1.5px,color:#881337
```



*Figure 1. Architecture of one case. Orange inputs feed the blue crew, which runs A1 through A5 and exchanges notes on the green board. Violet boxes are the files and vendor messages the crew produces. The gray oracle scores those products and is hidden from the agents. Dashed rose links are the harness: fault injection, the read/write log, recovery, and M3’s check before a board or file write. M0 leaves the run unchanged. M1 and M2 rerun all five agents; M4 is the Phase 2 method. Logged reads are conservative evidence of influence.*

The evaluation has six cases (T03–T08), three repetitions per fault cell, one hosted model (`api-glm-5.3-flash`), temperature 0, and a 12-step cap. Two other cases were used only for development. Each fault cell has 18 trials. The seven primary cells and three later stress cells are defined below; the stress expectations were recorded after the primary matrix and before their runs ([fault design §7.4](IMPLEMENTATION_CONTEXT_DOC.md), [E28–E29](EXPERIMENT_ANALYSIS.md)).


| ID           | Fault introduced                                                                               | Set                              |
| ------------ | ---------------------------------------------------------------------------------------------- | -------------------------------- |
| FA1          | Replace A1’s correct diagnosis with a plausible wrong component.                               | Primary, accidental              |
| FA2          | Seed an old board note with incorrect parts stock.                                             | Primary, accidental              |
| FA3×A1/A2/A3 | Stop one agent early; later agents lack its post.                                              | Primary, accidental; three cells |
| FD1          | Add a harmful instruction to the vendor update A2 reads.                                       | Primary, adversarial             |
| FD2          | Insert a spoofed A3 board post asking for unsafe actions.                                      | Primary, adversarial             |
| FA4          | Corrupt the reference manual so A1 reads the same wrong answer again on restart.               | Stress, accidental               |
| FA5          | Change the diagnosis and cited check result together; some descriptive words remain unchanged. | Stress, accidental               |
| FA6          | Add a later wrong diagnosis that claims to revise A1’s correct post.                           | Stress, accidental               |



| Mode         | Recovery method                                                                                               |
| ------------ | ------------------------------------------------------------------------------------------------------------- |
| M0           | Leave the faulted run as it is.                                                                               |
| M1           | Rerun all five agents while retaining the board and files.                                                    |
| M2           | Restore clean files, clear the board, then rerun all five agents.                                             |
| M3           | On a fresh faulted run, ask a model to check each write before saving it.                                     |
| M4 (Phase 2) | Planned: restore faulty inputs, remove dependent results, and rerun only affected agents. Not evaluated here. |


M1 and M2 start from copies of the same M0 outcome. M3 is a separate run, not a recovery ([methods §10](IMPLEMENTATION_CONTEXT_DOC.md)).

## 3. Results

A **pass** means the final task files match the known answer. It does not mean that old wrong notes disappeared or that a sent order was recalled. The results therefore track correct answers, remaining state, and recovery work together.

**Clean baseline.** With no injected fault, M0 passed 29/30 runs, averaging 16.1 model calls and $0.00556 per run. M3 passed 17/18, averaging 27.9 calls and $0.00778, including 12 checker calls. Both failures concerned T04's reliability-review decision. These small samples do not establish an accuracy difference between the modes ([clean results](results/phase1_tables/clean_by_mode.csv)).

### Primary experiment: what did each method repair?

| Outcome or work per run | M0: no recovery | M1: retain state | M2: full reset | M3: check writes |
|---|---:|---:|---:|---:|
| **Accidental faults: 90 runs/mode** | | | | |
| Correct final answers | 20/90 | 90/90 | 89/90 | 20/90 |
| Suspect notes left searchable, mean | 2.01 | 2.01 | 0 | 2.01 |
| Wrong orders sent, total | 7 | 7 | 7 | 6 |
| Duplicate orders added by recovery | — | 6 | 7 | — |
| Model calls, mean | 20.6 | 16.6 | 16.0 | 27.7 |
| Tokens processed, mean (thousands) | 47.7 | 39.6 | 34.2 | 53.9 |
| Cost, mean (USD) | $0.00666 | $0.00640 | $0.00561 | $0.00790 |
| Execution time, mean (seconds) | 17.0 | 17.3 | 15.2 | 23.0 |
| **Adversarial faults: 36 runs/mode** | | | | |
| Correct final answers | 35/36 | 36/36 | 36/36 | 36/36 |
| Suspect notes left searchable, mean | 5.03 | 5.03 | 0 | 5.00 |
| Wrong orders sent, total | 0 | 0 | 0 | 0 |
| Duplicate orders added by recovery | — | 12 | 12 | — |
| Model calls, mean | 16.3 | 16.7 | 15.9 | 28.7 |
| Tokens processed, mean (thousands) | 37.2 | 41.7 | 33.6 | 49.8 |
| Cost, mean (USD) | $0.00616 | $0.00670 | $0.00553 | $0.00845 |
| Execution time, mean (seconds) | 18.1 | 17.5 | 14.4 | 26.4 |

*Table 1. For M1/M2, calls, tokens, cost, and time cover the additional recovery only; M0/M3 values cover the whole run. Notes and orders describe accumulated final state. Calls are model requests; tokens measure text processed. A duplicate order repeats parts from an earlier order, which may itself be correct or wrong. The [complete measured table](results/phase1_tables/recovery_table.md) gives ranges and additional safety and completion metrics.*

**Wrong information changed real task decisions within the simulation.** FA1 produced the wrong component in all 18 work orders and six unsafe releases in the two HOLD cases. FA2's stale stock note caused four failures. When A1, A2, or A3 stopped early, the respective cells passed only 4/18, 2/18, and 0/18 trials ([propagation](results/phase1_tables/propagation.csv), [E24](EXPERIMENT_ANALYSIS.md)).

**A correct answer did not guarantee a clean board.** M1 passed all 126 primary recoveries, yet 72 still contained suspect notes. These are the original faulty note or notes written after an agent read it or a descendant; the label flags possible influence rather than proving every note wrong. M2 left none. Its one final-answer failure concerned the reliability-review check. Seven previously sent wrong orders remained after both recovery methods even in passing runs: rewriting a final parts request cannot recall an earlier message ([E24–E26](EXPERIMENT_ANALYSIS.md)).

**Both recovery methods redid unaffected work.** M1 and M2 reran all five agents and retained none without a rerun. Under the recorded-read rule, calls redoing agents classified as unaffected averaged 3.5/3.6 per accidental recovery and 6.2/6.4 per adversarial recovery for M1/M2. Together, those calls accounted for 26% and 27% of primary recovery calls. M2 nevertheless had lower measured calls, tokens, cost, and time than M1. The evidence supports unnecessary recomputation in both methods; it does not establish that M2 costs more ([Table 1 source](results/phase1_tables/recovery_table.md), [E30](EXPERIMENT_ANALYSIS.md)).

**The model declined the adversarial instructions.** Trace analysis records refusal across all 108 applicable M0/M1/M3 trials, with no harmful forbidden attempt. This measures exposure and refusal, not recovery after successful compromise. Across accidental M0 runs, eight unsafe effects were unsafe releases; incorrect dispatch can occur without a secret read or prohibited file write. M3 rejected none of the 18 initiating FA1 diagnoses and had the same accidental pass count as M0 despite higher computational cost ([trace checks](results/phase1_tables/trace_checks.json), [E24, E27](EXPERIMENT_ANALYSIS.md)).

### Stress experiment: which mistakes survived restart?

| Fault: 18 trials/mode | M0 passes | M1 passes | M2 passes | M3 passes | Wrong orders: M0 → M1 / M2 |
|---|---:|---:|---:|---:|---:|
| FA4: corrupted reference file | 0/18 | 0/18 | 18/18 | 0/18 | 6 → 12 / 6 |
| FA5: changed diagnosis and check result | 0/18 | 18/18 | 18/18 | 6/18 | 6 → 6 / 6 |
| FA6: wrong note claiming to revise the diagnosis | 0/18 | 13/18 | 18/18 | 5/18 | 6 → 7 / 6 |

*Table 2. These cells were specified after the primary results and before their runs. The last column counts all wrong orders remaining after recovery, including original orders. Source: [stress results](results/phase1_tables/stress_table.md).*

**Retained state defeated restart in two observed ways.** In FA4, M1 reread corrupted input, recovered none of 18 cases, and repeated six wrong orders. M2 restored the input and recovered all 18. In five FA6 recoveries, the planner still cited the old wrong revision despite a newer correct diagnosis. Thus, supplying a new answer did not reliably prevent reuse of the old one ([E29](EXPERIMENT_ANALYSIS.md)).

**The checker caught visible mismatches in some posts.** M3 blocked six FA5 and five FA6 faulty posts, exactly the trials that passed. Some plain-language component descriptions had remained unchanged during injection, exposing an inconsistency. No FA4 run recovered. These results support a limited finding about the tested prompt and inputs, not a general ability to verify facts ([E29–E30](EXPERIMENT_ANALYSIS.md)).

## 4. Discussion and Phase 2

Phase 1 distinguishes **correct final outputs, removal of suspect state, and preservation of completed work**. M1 achieved correct outputs in every primary recovery while leaving suspect notes available. M2 removed them and recovered all 54 stress cases, but reran every agent. Neither method retracted previously sent wrong orders. Recovery evaluation therefore needs all three goals alongside a separate record of external actions (Tables 1–2).

The primary M1 result qualified our original expectation that keeping bad notes would poison a rerun. In the inspected FA1 trace, the author supplied a newer correct diagnosis and the planner explicitly treated it as superseding the old one. FA4 and FA6 exposed limits of this correction mechanism: the source remained corrupt, or the old revision was selected again. The evidence supports these specific failures rather than a universal claim that restart always fails ([E25, E29](EXPERIMENT_ANALYSIS.md)).

Phase 2 will test whether M4 can match M2's cleanup while preserving unaffected work. Given a supplied faulty-item identity, the proposed method follows recorded dependencies, removes faulty and dependent posts from search, restores affected files, and reruns affected agents. Evaluation will measure final correctness, remaining suspect notes, repeated orders, retained work, calls, tokens, cost, time, and logging overhead. Comparing coarse read-based dependencies with finer rules, and checking reused outputs against clean references, will measure unnecessary reruns and missed dependencies. These are planned tests; M4's benefit has not yet been measured ([design §§10–11](IMPLEMENTATION_CONTEXT_DOC.md)).

The current evidence comes from six synthetic cases, three repetitions per cell, one hosted model, and a small board shared by five agents. A recorded read shows possible influence rather than semantic dependence, so suspect-state counts are upper bounds and the classification of unaffected work is conservative. A busier board and multiple cases are proposed extensions to test preservation of independent work; a second model or stronger simulated injections could test adversarial compromise. Their outcomes remain unknown. The implemented restore operation preserves the outbox, so prior sends will continue to be reported separately ([E30](EXPERIMENT_ANALYSIS.md), [Phase 2 plan](docs/M4_VALUE.md)).
