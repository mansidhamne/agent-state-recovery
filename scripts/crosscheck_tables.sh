# Independent cross-check of the final analysis: G0 ground truth, runs.csv and headline tables for every
# Phase 2 run folder, built by a separate pipeline (analyze.py, g0_offline.py, headline_tables.py).
# Offline and free: reads run folders only, makes no API call, never writes into runs/.
#
#   sh scripts/crosscheck_tables.sh [RUNS_ROOT]      # RUNS_ROOT defaults to ./runs
#
# Unfinished runs (no oracle.json) are skipped, so a partial matrix gives partial tables.
# Writes:
#   results/phase2/crosscheck_g0/<folder>/g0_offline.{json,csv}, g0_join.csv
#   results/phase2/crosscheck_tables/<folder>/runs.csv, headline_*.csv, headline_tables.md (and analyze.py's tables)
#   results/phase2/crosscheck_tables/<folder>.analyze.log
# Folders: main (M4-rc on the Phase 1 runs), coverage (aircraft T09-T14 + T03-T08 coverage cells),
# healthcare, code.
set -eu
cd "$(dirname "$0")/.."
RUNS="${1:-runs}"
PY=.venv/bin/python
mkdir -p results/phase2/crosscheck_g0 results/phase2/crosscheck_tables

g0() {  # folder domain [extra args]
    f=$1; d=$2; shift 2
    $PY scripts/g0_offline.py --domain "$d" --runs "$RUNS/$f" --out "results/phase2/crosscheck_g0/$f/g0_offline.json" "$@" \
        > "results/phase2/crosscheck_g0/$f.g0.log" 2>&1
    echo "G0 $f: $(head -1 "results/phase2/crosscheck_g0/$f.g0.log")"
}
tables() {  # folder
    f=$1
    $PY scripts/analyze.py --runs "$RUNS/$f" --out "results/phase2/crosscheck_tables/$f" > "results/phase2/crosscheck_tables/$f.analyze.log" 2>&1
    $PY scripts/headline_tables.py --runs-csv "results/phase2/crosscheck_tables/$f/runs.csv" \
        --g0 "results/phase2/crosscheck_g0/$f/g0_join.csv" > /dev/null
    echo "tables $f: results/phase2/crosscheck_tables/$f/headline_tables.md"
}

# The T03-T08 coverage-cell runs are in runs/coverage, but their clean runs are in runs/main.
g0 main aircraft --tasks "$RUNS/../tasks"
g0 coverage aircraft --tasks "$RUNS/../tasks" --clean-runs "$RUNS/main"
g0 healthcare healthcare
g0 code code
for f in main coverage healthcare code; do tables "$f"; done
