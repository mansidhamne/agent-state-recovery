# CSE 291A Option 5: requirements and where they are met

This project was built for Option 5 of CSE 291A (Systems for LLMs and AI Agents, UC San Diego, Fall 2026). This page maps
each requirement of the assignment to where the repository or the report shows it.

| The assignment asks for | Where it is shown |
|---|---|
| A small workflow with outcomes checked by a program | Three agent teams ([How it works](../README.md#how-it-works)); the answer-key checker in `src/mccr/oracle.py` |
| Wrong results, malicious instructions, timeouts and stale outputs injected at controlled stages | [Fault table](../README.md#the-dataset); `src/mccr/faults.py`; [`docs/datasets.md`](../docs/datasets.md) |
| Accidental and adversarial faults kept separate | [Accidental and adversarial table](../README.md#results-at-a-glance); `fault_classes` in each `domains/*/domain.yaml` |
| Messages, artifacts, tool actions and dependencies recorded | [What the harness records](../README.md#what-the-harness-records); [`docs/design.md`](../docs/design.md#the-event-log) |
| Checking that the workflow really depends on the injected result | The four kinds of agent and the coverage gate ([Dataset](../README.md#the-dataset)); report Fig. 2; `results/phase2/dataset_checks/` |
| Meaningful propagation paths | The worked example in [The setting](../README.md#the-setting); report Fig. 1 and Section 6 |
| A full-restart baseline and an always-verify comparison with its cost | Restart on kept state and full reset ([Results](../README.md#results-at-a-glance)); verify every write in the [Phase 1 report](../report/phase1/phase1_report.pdf) (footnote under the methods table) |
| Selective recovery: dependency-aware invalidation, state restored, only necessary steps rerun | [Selective recovery in five steps](../README.md#selective-recovery-in-five-steps); `src/mccr/provenance.py`, `src/mccr/recovery.py` |
| Shared-state dependencies handled (board and files) | Board and file repair; the two "no file repair" ablations ([Why simpler fixes fall short](../README.md#results-at-a-glance)) |
| Changes that cannot simply be rewound (files, outside actions) | [When the environment has moved on](../README.md#the-setting); safety paragraph in [Results](../README.md#results-at-a-glance) |
| Detection distinguished from recovery | Every method gets the same faulty item ([Limitations](../README.md#limitations)) |
| Identical fault schedules and budgets for every method | Every recovery starts from a copy of the same faulted run |
| Reused results checked to remain valid | "Missed damage" judges every kept agent's outputs against clean runs ([`docs/metrics.md`](../docs/metrics.md)) |
| Clean success, propagation, correctness, unauthorized actions, recomputed stages, retained work, latency, cost, tracking overhead | All in [Results](../README.md#results-at-a-glance): clean and no-recovery rows, safety paragraph, agents rerun (the rest are kept), recovery time, calls and dollars, bookkeeping overhead; definitions in [`docs/metrics.md`](../docs/metrics.md) |
| The trade-off between recovery precision and bookkeeping overhead | Report Fig. 4 (the two errors) and Section 6.5: recording costs about 0.1% of run time |
| Where selective recovery succeeds or fails | Report Sections 6.3 and 6.4 (the dropped note, and what selective recovery cannot fix) |
| The workflow, harness, recovery mechanism and traces | This repository ([Repository map](../README.md#repository-map)); the raw runs as [release downloads](../README.md#reproduce-the-results) |
