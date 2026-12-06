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

