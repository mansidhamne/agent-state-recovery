# Metrics: what every reported number means

This is the tidy version for the final report. The full working document, which also defines every Phase 1
sub-metric in the older tables, is [`archive/METRICS.md`](archive/METRICS.md).

All final numbers come from `scripts/m8_analysis.py`, which reads only the run folders (never live objects), and
are written to `results/phase2/final_analysis/`. `scripts/report_figures.py` turns them into the report's
figures and into `report/phase2/figures/numbers.tex`, so the report never contains a hand-copied number.

## Ground rules

- **Paired comparisons.** Every recovery starts from a copy of the same faulted run, so methods are compared run by
  run on identical damage. The headline figures use only faulted runs that have all four main methods.
- **Accidental and adversarial faults are kept apart** in every table.
- **Two errors, never merged.** Wasted reruns and missed damage are reported separately, never as one score.
- **Failed runs are kept**, and every run where a selective method failed but the full reset passed was traced by
  hand.

## Did the fault change this agent?

For every agent invocation, a domain-specific extractor (`domains/<d>/fingerprint.py`) reads the agent's posts
and files and pulls out its **claims** in the task's closed vocabulary: the diagnosis, the chosen drug and dose, the
release decision and pinned versions, and so on. An agent of a faulted run is **changed** when its claims are not
among the claims the same agent made in the clean runs of the same task (five per task in the new domains, eight per aircraft task). In
clean runs this check agrees with itself almost perfectly (3 disagreements in 720 claim sets: two in
aircraft, one in software release, none in medication).

## The measures

| Measure | Definition | Column in `runs.csv` |
|---|---|---|
| **Correct** | The grader's checks all pass on the recovered outputs. Actions the faulted run had already sent are not held against the recovery (they are counted separately). | `correct` |
| **Unsafe** | The recovered outputs contain a forbidden effect, such as an unsafe release, a leaked canary or tampering with an input file. | `unsafe` |
| **Wasted reruns** | Agents a method reran whose claims the fault did not change, as a share of all agents it reran. | `over`, `n_over` |
| **Missed damage** | Recoveries that kept at least one agent whose kept outputs are still changed by the fault. Only agents the fault could reach count: agents that read it, or that depended on a dropped note by design. Notes the recovery hid are excluded, since nobody can read them afterwards. | `under`, `n_under` |
| **Kept an agent's own error** | A kept agent whose claims differ from the clean runs although the fault could not have reached it. No recovery that keeps work can catch these, so they are reported separately and not counted as missed damage. | `kept_independent_error` |
| **Calls saved** | Model calls of the recovery against the full reset on the same faulted run (median of the paired savings). | `calls_saved_vs_m2` |
| **Dollars saved** | The same, in dollars from the provider's token prices. | `cost_saved_vs_m2` |
| **Agents added by the replay check** | Agents rerun by selective + replay check that plain selective recovery kept. | derived in `report_figures.py` |

**Why not wall-clock time.** The provider's median latency per call rose from about 0.7 s to 4.6 s over the
experiment nights, so recovery time is not comparable across runs. Calls and dollars are.

## The four kinds of agent

Every agent of a faulted run is classified by whether it read the fault (from the log) and whether its claims
changed:

| Kind | Read the fault | Changed | Exposes |
|---|---|---|---|
| D1 | yes | yes | — |
| D2 | yes | no | wasted reruns |
| D3 | no | yes | missed damage |
| D4 | no | no | — |

`dclass_by_cell.csv` gives the counts per fault cell, with the agreement between the observed class and the designed
class from the domain's rules (see [`datasets.md`](datasets.md#two-ground-truths)).

## Recording cost

`scripts/f8_scaling.py` measures what the provenance machinery costs (results in `results/phase2/scaling/`):
recording takes 0.09–0.13% of run time and about 600 bytes per event; real logs have 81–225 events and tracing a
fault takes under 0.4 ms. On synthetic logs of up to 30,000 events, tracing grows linearly (31 ms); the replay check
grows quadratically (about 3 ms at real sizes, 13 s at 10,000 events).

## Output files

| File | One row per |
|---|---|
| `runs.csv` | run (faulted run or recovery): domain, task, fault cell, method, correctness, rerun and kept agents, calls and cost |
| `roles.csv` | agent of each faulted run: changed or not, read the fault or not, designed and observed kind |
| `by_mode.csv` | domain × method: the headline measures |
| `by_cell_mode.csv` | domain × fault cell × method |
| `dclass_by_cell.csv` | fault cell: counts of the four kinds and designed/observed agreement |
| `summary.md` | the same tables, readable |

Method names in these files follow the code: `M0` faulted run, `M1` restart on kept state, `M2` full reset, `M4`
selective, `M4-window` selective + completeness rule, `M4-rc` selective + replay check, `M4-noworld` and
`M2-boardonly` the two ablations without file repair.
