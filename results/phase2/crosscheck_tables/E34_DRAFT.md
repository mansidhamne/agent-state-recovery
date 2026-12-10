# E34 (DRAFT, partial data): K9 live matrix, compared with E32

**Status:** draft, written 2026-12-09 ~09:00 Pacific during K9. It covers **Krishna's half only** (shares `0/4` and `1/4`,
tier 1: blocks A–E). Mansi's shares `2/4` and `3/4`, block F (ablations), G (M1) and H (M3) are not in it. Every number
below changes when `sh scripts/k9_analysis.sh` is rerun on the merged folders; this file is then folded into
EXPERIMENT_ANALYSIS.md as E34, with the trace-level explanations E32's rule requires.

- Tables: `results/k9_tables/<folder>/headline_tables.md` (and `headline_by_mode.csv`, `headline_by_cell.csv`,
  `headline_runs.csv`); G0: `results/k9_checks/<folder>/g0_offline.{json,csv}`, `g0_join.csv`. Built by
  `scripts/k9_analysis.sh` (plan.md K11).
- Folders: `main` = M4-rc on the Phase 1 faulted runs (block A); `coverage` = aircraft T09–T14 × 16 cells plus T03–T08 ×
  the 6 coverage cells (B, C); `healthcare` (D); `code` (E).
- Clean recovery = `pass_ignoring_irreversible` and no tainted state left (METRICS.md row 1). Cost saved = median, in
  dollars, against M2 on the same faulted run.

## Headline per domain (primary-accidental panel unless noted)

| Folder | M0 | M2 | M4 | M4-window | M4-rc | Cost saved M4 / M4-window / M4-rc | OI vs G0 M2 / M4 / M4-window / M4-rc |
|---|---|---|---|---|---|---|---|
| main (aircraft, Phase 1 runs) | 6/90 | 89/90 | 89/90 | 90/90 | 45/45 | 11% / 8% / 8% | 42% / 25% / 25% / 24% |
| coverage (aircraft) | 32/121 | 120/120 | 114/120 | 113/120 | **119/120** | 21% / 23% / 18% | 72% / 54% / 54% / 60% |
| healthcare | 8/119 | 116/118 | 116/118 | 116/118 | 113/118 | 21% / 29% / 26% | 70% / 52% / 46% / 49% |
| code | 11/109 | 89/109 | 91/109 | 90/109 | 93/109 | 15% / 17% / 16% | 67% / 59% / 58% / 58% |

Adversarial panels: M2, M4, M4-window and M4-rc are equal or within 1 run everywhere (main 36 / 35 / 35 / 18 of 19;
coverage 48/48 for all; healthcare 36/36 for all; code 40 / 39 / 39 / 40 of 45). Cost saved there is larger: healthcare
55% / 46% / 50%, code 48% / 49% / 49%, coverage 23% / 25% / 24%.

## Against E32

| E32 prediction | Result so far | Verdict (provisional) |
|---|---|---|
| C. FA7 omissions that matter: L-run and L-window **miss** them (under-invalidation > 0 by G0); **M4-rc catches them** | Aircraft FA7r: the omission broke M0 in 6 of 15 runs. M4 and M4-window rerun A2 only and fail all 6; M4-rc reruns A2–A5 and passes all 6 (T03, T05, T07, T08, T09, T13). In one other run (T14 r0) M4 and M2 pass but M4-rc fails: a trace is owed. G0: M4 / M4-window keep 12 affected agents in 8 accidental runs; M4-rc 1 in 1. Code FA7xC3: M4 fails 5 runs that M2 passes, M4-rc 1. Healthcare FA7xH3: 1 for M4, 0 for M4-rc | **met** |
| C. M4-rc's price: retrieval closure adds agents where the omission did not matter | Aircraft FA7l: M0 21/21 correct, yet M4-rc adds 2 agents in all 15 runs (G0: over-invalidation). Mean RC additions per accidental run: coverage 0.73, code 0.33, healthcare 0.24; 0 in every adversarial panel and on the Phase 1 runs | as expected (stated as the trade-off, not pre-registered as a number) |
| A1 (extended to the new folders): M4 / M4-window within 1 run of M2 per cell | Holds on `main` and healthcare. Fails only in FA7r (above) on coverage, plus T14 FA5 r1 and T13 FA1 r1. In code, run-level outcomes disagree **both ways** (M4-rc fails 9 runs M2 passes and passes 13 runs M2 fails), so code recovery is dominated by rerun nondeterminism; M2 itself is only 89/109 | met, except FA7 (predicted) and code (noise) |
| C. Healthcare and code: M4 ≈ M2; cost saved larger than aircraft because the crews are wider | M4 ≈ M2 in both. Cost saved accidental: healthcare 21% / 29% (M4 / M4-window), code 15% / 17%, vs aircraft coverage 21% / 23% and `main` 11% / 8%. Adversarial: healthcare 55%, code 48%, vs aircraft 23% | met for healthcare and adversarial; mixed for code accidental |
| B. Over-invalidation: M4 below M2 | Every folder: M4 / M4-window 46–59% vs M2 67–72% (accidental) | met; levels higher than E32's aircraft 29% / 27% because the coverage cells and new crews have more readers that are not fooled |
| M4-rc on the Phase 1 runs = M4-window | 45/45, 18/19 and 27/28 clean; rerun sets identical to M4-window's; RC adds 0 agents | met (as K3 found offline) |

## Caveats before this becomes E34

1. **Half the data.** n per mode is about half the final; Mansi's shares add the other half of every cell.
2. **G0 for code (and to a lesser degree healthcare) is weak on half the clean runs.** Noise floor (leave-one-out):
   code C3 18.8%, C6 6.2%; healthcare H3 12.5%, H5 6.2%; aircraft 0%. Code under-invalidation outside FA7 (C1 flagged 15
   times; in the adversarial panel 14 agents in 13 runs for all M4 modes) is mostly C1, which runs before the fault in
   most of those cells, so it is likely reference-set sparsity, not unsafe reuse. Recompute with all clean runs
   before reporting UI for code.
3. **Trace-level explanations** (E32 rule) still owed for every run where an M4 mode fails and M2 passes:
   coverage T14 FA5 r1, T13 FA1 r1 (M4-window), T14 FA7r r0 (M4-rc); healthcare HC04 FA2 r2, HC06 FA1 r0, HC08 FA7 r2,
   and the 5 M4-rc cases (HC04 FA3 r1, HC05/HC06 N2 r2, HC07 N3 r1, HC08 FA3 r0); code: the lists in
   `headline_runs.csv`, to be read against the 13 opposite cases.
4. **Recovery time** is still confounded by provider latency (median 1.4–1.6 s per call during K9, vs 0.7–0.85 s in
   E33); report calls and dollars, not wall time.
