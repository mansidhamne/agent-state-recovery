#!/bin/sh
# K9: the full Phase 2 live matrix of the built modes (plan.md "K9", 2026-12-08), one share of four.
#
#   source ~/.mccr_env && caffeinate -i sh scripts/k9_chain.sh 0/4 2>&1 | tee -a runs/k9_s0.log
#
# Shares: Krishna's key runs 0/4 and 1/4 (two terminals), Mansi's key runs 2/4 and 3/4. Two processes per
# key use about 90 of its 100 requests/min. A faulted run and all its recoveries fall in the same share
# (the M0 and recovery grids have the same order), so each machine needs only its own runs.
#
# Order: tier 1 (what the report needs most) for every matrix, then tier 2. Finished runs are skipped, so
# rerunning the same command after a stop resumes. A folder that did not finish stops that job with an error:
# move it aside (never delete it) and rerun.
#
# Folders: runs/main (M4-rc on the Phase 1 faulted runs), runs/coverage (aircraft T09-T14 and the T03-T08
# coverage cells), runs/healthcare, runs/code.
set -u
SLICE="${1:?usage: k9_chain.sh i/4}"
cd "$(dirname "$0")/.."
PY=".venv/bin/python scripts/run_matrix.py --backend tritonai --slice $SLICE"
ALL16="FA1xA1,FA2xseed,FA3xA1,FA3xA2,FA3xA3,FD1xA2,FD2xA3,FA4xA1,FA5xA1,FA6xA1,FA4oxA1,FA7rxA2,FA7lxA3,FA2hxseed,FD1pxA2,FD2pxA3"
T1="M0,M2,M4,M4-window,M4-rc"

step() { echo "=== k9 $SLICE $(date -u +%Y-%m-%dT%H:%MZ) $*"; }

# ---- Tier 1 ----
step "A aircraft M4-rc on the Phase 1 faulted runs"
$PY --tasks eval --runs runs/main --cells cells --blocks M4-rc
$PY --tasks eval --runs runs/main --cells stress_cells --blocks M4-rc

step "B aircraft coverage tasks T09-T14, 16 cells"
$PY --tasks coverage --runs runs/coverage --cells "$ALL16" --blocks "clean,$T1"

step "C aircraft T03-T08, the 6 coverage cells"
$PY --tasks eval --runs runs/coverage --cells coverage_cells --blocks "$T1"

step "D healthcare"
$PY --domain healthcare --tasks eval --runs runs/healthcare --blocks "clean,$T1"

step "E code"
$PY --domain code --tasks eval --runs runs/code --blocks "clean,$T1"

# ---- Tier 2 ----
step "F ablations on file cells"
$PY --tasks coverage --runs runs/coverage --cells FA4xA1,FD1xA2,FA4oxA1,FD1pxA2 --blocks M4-noworld,M2-boardonly
$PY --tasks eval --runs runs/coverage --cells FA4oxA1,FD1pxA2 --blocks M4-noworld,M2-boardonly
$PY --domain healthcare --tasks eval --runs runs/healthcare --cells FA4xH1,FD1xH4 --blocks M4-noworld,M2-boardonly
$PY --domain code --tasks eval --runs runs/code --cells FA4xC1,FD1xC3 --blocks M4-noworld,M2-boardonly

step "G M1"
$PY --tasks coverage --runs runs/coverage --cells "$ALL16" --blocks M1
$PY --tasks eval --runs runs/coverage --cells coverage_cells --blocks M1
$PY --domain healthcare --tasks eval --runs runs/healthcare --blocks M1
$PY --domain code --tasks eval --runs runs/code --blocks M1

step "H M3"
$PY --tasks coverage --runs runs/coverage --cells "$ALL16" --blocks M3
$PY --tasks eval --runs runs/coverage --cells coverage_cells --blocks M3
$PY --domain healthcare --tasks eval --runs runs/healthcare --blocks M3
$PY --domain code --tasks eval --runs runs/code --blocks M3

step "k9 chain finished"
