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

(No live Phase 2 runs yet. Next: drift check, then the dev pilot. Commands are in PHASE2_UPDATE_FOR_MANSI.md §7.)
