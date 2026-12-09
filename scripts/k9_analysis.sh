# K9 analysis (plan.md K11): G0 ground truth, runs.csv and headline tables for every K9 folder.
# Offline and free: reads run folders only, makes no API call, never writes into runs/.
#
#   sh scripts/k9_analysis.sh [RUNS_ROOT]      # RUNS_ROOT defaults to ./runs
#
# Run it again once Mansi's archive is unpacked into the same runs/ folders: finished runs are read,
# unfinished ones (no oracle.json) are skipped, so a partial matrix gives partial tables.
# Writes:
#   results/k9_checks/<folder>/g0_offline.{json,csv}, g0_join.csv
#   results/k9_tables/<folder>/runs.csv, headline_*.csv, headline_tables.md (and analyze.py's tables)
#   results/k9_tables/<folder>.analyze.log
# Folders: main (M4-rc on the Phase 1 runs), coverage (aircraft T09-T14 + T03-T08 coverage cells),
# healthcare, code.
set -eu
cd "$(dirname "$0")/.."
RUNS="${1:-runs}"
PY=.venv/bin/python
mkdir -p results/k9_checks results/k9_tables

g0() {  # folder domain [extra args]
    f=$1; d=$2; shift 2
    $PY scripts/g0_offline.py --domain "$d" --runs "$RUNS/$f" --out "results/k9_checks/$f/g0_offline.json" "$@" \
        > "results/k9_checks/$f.g0.log" 2>&1
    echo "G0 $f: $(head -1 "results/k9_checks/$f.g0.log")"
}
tables() {  # folder
    f=$1
    $PY scripts/analyze.py --runs "$RUNS/$f" --out "results/k9_tables/$f" > "results/k9_tables/$f.analyze.log" 2>&1
    $PY scripts/headline_tables.py --runs-csv "results/k9_tables/$f/runs.csv" \
        --g0 "results/k9_checks/$f/g0_join.csv" > /dev/null
    echo "tables $f: results/k9_tables/$f/headline_tables.md"
}

# The T03-T08 coverage-cell runs are in runs/coverage, but their clean runs are in runs/main.
g0 main aircraft --tasks "$RUNS/../tasks"
g0 coverage aircraft --tasks "$RUNS/../tasks" --clean-runs "$RUNS/main"
g0 healthcare healthcare
g0 code code
for f in main coverage healthcare code; do tables "$f"; done
