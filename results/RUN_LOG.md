# RUN_LOG.md: live experiment runs, Phase 2

One entry per block run against the real model (TritonAI), newest last. Linked from [plan.md](../plan.md). Offline
checks and scripted runs go in `plan.md`, not here.

Template:

```
## <YYYY-MM-DD HH:MM> <block> (<where: mccr-2 / laptop>)
- Command: <exact command>
- Git commit: <hash on phase2_krishna>          Key: <1 of 2 / slice i/n>
- Runs: <done> done, <skipped> skipped, <failed> failed   (expected <n>)
- Ended: <HH:MM>   Cost: <$ from runs.csv recovery_cost_usd / cost_usd>
- Checks: <go/no-go conditions and whether they held>
- Notes: <anything unexpected; folder moved aside, rate limits, …>
```

---

(The drift check was run by Mansi on Dec 3: 18/18 clean, no drift; see PHASE2_PLAN.md v5 §0.)

## 2026-12-06 07:14 UTC (Dec 5, 23:14 Pacific) K1 dev pilot (Krishna's laptop)
- Command: `.venv/bin/python scripts/run_matrix.py --backend tritonai --tasks dev --reps 1 --runs runs/pilot_p2 --cells FA1xA1,FA4xA1,FD2xA3,FA6xA1 --blocks M0,M2,M4,M4-window,M4-noworld,M2-boardonly`
- Git commit: 837e039 on phase2_krishna          Key: Krishna's, no slicing
- Runs: 48 done, 0 skipped, 0 failed   (expected 48: 8 faulted M0 + 40 recoveries; dev tasks T01–T02, never reported)
- Ended: 07:30 UTC (15.7 min)   Cost: $0.268 (M0 $0.052, recoveries $0.216; about $0.0056 per recovery)
- Checks (all held):
  - every run status ok;
  - M4 and M4-window clean in 8/8, like M2;
  - M4-window kept A1 on FA6 in both tasks (reran A3–A5);
  - M4-noworld and M2-boardonly not clean on FA4 in both tasks (corrupted FIM left), clean on FA1/FA6/FD2;
  - wasted share 0 for every M4 mode;
  - `tree_hash_ok` true for M4 and M4-window, false for M4-noworld;
  - no tainted post live after any recovery;
  - M4 cheaper than M2 in all 8 pairs (cost saved 1–47%, largest on FD2).
- Verdict: **GO** for the live M4 / M4-window blocks and the K2 ablations.
- Tables: `results/pilot_p2_tables/` (runs.csv, headline_*.csv, headline_tables.md).


## 2026-12-06 07:35 UTC (Dec 5, 23:35 Pacific) K1/K2 live: M4, M4-window, ablations (Krishna's laptop)
- Command (three blocks, one after another, under `caffeinate`, output in `runs/k1_live.log`):
  - `.venv/bin/python scripts/run_matrix.py --backend tritonai --tasks eval --runs runs/main --cells cells --blocks M4,M4-window`
  - `... --cells stress_cells --blocks M4,M4-window`
  - `... --cells FA4xA1,FD1xA2 --blocks M4-noworld,M2-boardonly`
- Git commit: cbbf64b on phase2_krishna          Key: Krishna's, no slicing
- Runs: 432 done, 0 skipped, 0 failed   (expected 432 = 180 M4 + 180 M4-window on the Phase 1 faulted runs, primary
  and stress, + 36 M4-noworld + 36 M2-boardonly on FA4/FD1). Each recovery is a new sibling folder in `runs/main`;
  no Phase 1 folder was touched.
- Ended: 09:30 UTC (01:30 Pacific), 1 h 55 min   Cost: $2.31 (M4 $0.93, M4-window $0.91, M4-noworld $0.22,
  M2-boardonly $0.25), 5,394 calls
- Checks:
  - every block reported `failed jobs: 0`;
  - 3 recoveries ended `degraded` (step cap): T06 FA1 r2 M4, and T06 FA5 r1 both M4 and M4-window. These are model
    looping, explained in EXPERIMENT_ANALYSIS E33;
  - `tainted_live_posts` 0 and `undo_conflicts` 0 in all 432; `tree_hash_ok` 360/360 for M4 and M4-window, and
    false for all 36 M4-noworld runs, as designed.
- Notes: the median model latency per call was higher than in November (M2 700 ms; tonight M4 846 ms, M4-window
  1,025 ms), so wall-time comparisons with M2 are confounded by the provider (E33).
- Tables: `results/phase2_tables/` (`analyze.py --runs runs/main --out results/phase2_tables`, then
  `headline_tables.py --runs-csv results/phase2_tables/runs.csv`). Analysis: EXPERIMENT_ANALYSIS E33.
