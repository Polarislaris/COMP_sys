#!/usr/bin/env bash
# Build and run the full experiment, saving machine info + CSV results.
# Usage: ./run.sh [reps]        (default reps = 5)
set -e
cd "$(dirname "$0")"
REPS=${1:-5}
HOST=$(hostname -s)
OUT=results_${HOST}.csv
INFO=machine_${HOST}.txt

make mm

# Record hardware / compiler info for the report
{
  echo "host: $HOST"; date
  echo; gcc --version | head -1
  echo; (lscpu 2>/dev/null || sysctl -a 2>/dev/null | grep -E 'machdep.cpu.brand|cachesize') \
        | grep -Ei 'model name|cache|brand|^CPU\(s\)|MHz'
} > "$INFO"
cat "$INFO"

# Pin to one CPU core if taskset exists (reduces timing noise)
PIN=""
command -v taskset >/dev/null && PIN="taskset -c 0"

echo "Running with $REPS reps, writing $OUT ..."
$PIN ./mm "$REPS" > "$OUT"
echo "Done. Results in $OUT"
grep -q FAIL "$OUT" && echo "WARNING: some configs FAILED verification" || echo "All configs PASS"
