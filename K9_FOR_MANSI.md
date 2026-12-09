# K9 live matrix: what Mansi's machine runs (from Krishna, 2026-12-08)

Plan of record: `plan.md`, section "K9" (2026-12-08). Script: `scripts/k9_chain.sh`.

## What is happening
- **Krishna and Mansi run the full Phase 2 live matrix of the built modes tonight, split four ways.**
  - Krishna's key runs shares `0/4` and `1/4` on his laptop.
  - **Mansi's key runs shares `2/4` and `3/4`.**
  - Two processes per key use about 90 of the key's 100 requests/min.
- **In total:** 7,758 runs, about 158k calls, about $65 (about $32 per key). About 15 hours if all four shares run
  at once.
- **Tier 1 runs first, in this order:**
  - A: M4-rc on the 180 Phase 1 faulted runs;
  - B: aircraft coverage T09–T14 × 16 cells;
  - C: T03–T08 × the 6 coverage cells;
  - D: healthcare;
  - E: code.
- **Tier 2 follows:** F ablations, G M1, H M3.
- **Each share is independent.** A faulted run and all its recoveries fall in the same share, so your machine needs
  only its own runs plus the Phase 1 runs in `runs/main`.

## Steps (on Mansi's laptop or `mccr-2` in tmux)
1. Pull, then run the tests:
   ```bash
   git pull --rebase origin phase2_krishna
   PYTHONPATH=src .venv/bin/python -m pytest -q
   ```
   Expect 519 passed, 1 skipped, or more if you've added tests.
2. Check that `runs/main` holds the Phase 1 runs (768 folders, including the 180 faulted `__M0__` runs of T03–T08).
   Block A starts its recoveries from them.
   - `runs/coverage`, `runs/healthcare` and `runs/code` must be new or empty, except for runs made by this same
     chain.
   - Never edit or delete anything in `runs/`.
3. Start two processes, each in its own terminal or tmux window, with Mansi's key in `TRITONAI_API_KEY`. Don't print
   the key.
   ```bash
   caffeinate -i sh scripts/k9_chain.sh 2/4 2>&1 | tee -a runs/k9_s2.log
   ```
   ```bash
   caffeinate -i sh scripts/k9_chain.sh 3/4 2>&1 | tee -a runs/k9_s3.log
   ```
   - On Linux (`mccr-2`) leave out `caffeinate -i`.
   - Load the key the way your machine already does, e.g. `source ~/.mccr_env`.
4. In the first 10 minutes, check that block A prints `done ..._recovered_M4-rc` lines and no `FAILED` lines.
   ```bash
   grep -c "^done" runs/k9_s2.log
   grep FAILED runs/k9_s2.log
   ```
   Each `run_matrix.py` call ends with `failed jobs: N`.
5. **If a process stops** (sleep, network, crash), run the same command again: finished runs are skipped.
   - If it then says a folder "exists but did not finish", move that folder into `runs/_interrupted/`. Never delete
     it. Then rerun.
6. **Stop rule (v5 §8):** a block costing over 2× its estimate is paused and checked. Check the key's spend
   between blocks; the TritonAI proxy headers are in each `llm_call` event.
7. **When both shares print `k9 chain finished`** (or at the cut-off we agree):
   - Add a `results/RUN_LOG.md` entry: machine, commands, start and end times, done and failed counts per block,
     cost.
   - Pack the new runs for Krishna:
     ```bash
     COPYFILE_DISABLE=1 tar -czf runs_k9_mansi.tgz runs/coverage runs/healthcare runs/code runs/main/*__recovered_M4-rc runs/k9_s2.log runs/k9_s3.log
     ```
   - Send that archive outside git, as `runs/` is gitignored. The tables are then built over the union of both
     machines' runs.

## Rules
- Branch `phase2_krishna`. Always `git pull --rebase` before pushing; never force-push.
- Don't change `scripts/k9_chain.sh` or `scripts/run_matrix.py` mid-run without telling Krishna. Both machines must
  run the same job lists, or the shares stop lining up.
- Anything unexpected (many `FAILED`, rate-limit errors, a degraded share well above M7's ~22%) goes in RUN_LOG and
  to Krishna before changing anything.

## Expected timing (all four shares running)
- Tier 1 done in about 10 h; tier 2 in about 5.5 h more.
- Block D (healthcare) starts after about 3 h, E (code) after about 6.5 h.
