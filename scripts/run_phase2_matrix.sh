#!/bin/sh
# The full Phase 2 live matrix, exactly as run for the final report, as one share of four.
#
#   export TRITONAI_API_KEY=...
#   sh scripts/run_phase2_matrix.sh 0/4      # then 1/4, 2/4, 3/4 (two API keys, two terminals each)
#   sh scripts/run_phase2_matrix.sh 0/1      # everything in one process
#
# A faulted run and all of its recoveries fall in the same share, so shares can run on different machines.
# Finished runs are skipped, so rerunning the same command after a stop resumes; a folder that did not finish
# stops its job with an error (move it aside and rerun).
#
# Folders: runs/main (the Phase 1 faulted runs, recovered again), runs/coverage (aircraft tasks T09-T14 and
# the coverage faults on T03-T08), runs/healthcare, runs/code.
# Tier 1 (blocks A-E) is what the report uses most; tier 2 adds the ablations (F), restart on kept state (G)
# and verify-every-write (H, not run in Phase 2).
set -u
SLICE="${1:?usage: run_phase2_matrix.sh i/4}"
cd "$(dirname "$0")/.."
PY=".venv/bin/python scripts/run_matrix.py --backend tritonai --slice $SLICE"
ALL16="FA1xA1,FA2xseed,FA3xA1,FA3xA2,FA3xA3,FD1xA2,FD2xA3,FA4xA1,FA5xA1,FA6xA1,FA4oxA1,FA7rxA2,FA7lxA3,FA2hxseed,FD1pxA2,FD2pxA3"
T1="M0,M2,M4,M4-window,M4-rc"

step() { echo "=== phase2 $SLICE $(date -u +%Y-%m-%dT%H:%MZ) $*"; }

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
