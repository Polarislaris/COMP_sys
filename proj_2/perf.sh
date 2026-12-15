#!/usr/bin/env bash
# Count L1 data-cache loads/misses for each config with Linux perf,
# and normalize by n^3 to get misses per inner-loop iteration
# (compare with the lecture's theory: ijk/jik 1.25, kij/ikj 0.5, jki/kji 2.0).
#
# Usage:  ./perf.sh [n ...]   default n = 100 200 250 256 300 400 500 512 600 750 1000 1024
#         CORE=15 ./perf.sh 500 512   pin to CPU 15 (default: CPU 0)
#
# Note: counts include the O(n^2) matrix initialization, which is
# negligible compared with the O(n^3) multiply for n >= ~200.
set -e
cd "$(dirname "$0")"
make -s mm

SIZES=${*:-100 200 250 256 300 400 500 512 600 750 1000 1024}
CORE=${CORE:-0}
OUT=perf_$(hostname -s).csv
PIN=""
command -v taskset >/dev/null && PIN="taskset -c $CORE"
CONFIGS="ijk jik ikj kij jki kji tiled_ijk:16 tiled_ijk:32 tiled_ijk:64 tiled_ikj:16 tiled_ikj:32 tiled_ikj:64"

echo "n,impl,tile,l1_loads,l1_misses,loads_per_iter,misses_per_iter,miss_rate" > "$OUT"
for n in $SIZES; do
  for cfg in $CONFIGS; do
    impl=${cfg%%:*}; tile=0
    [[ $cfg == *:* ]] && tile=${cfg##*:}
    # perf -x, writes CSV lines (value,unit,event,...) to stderr
    stats=$(MM_ONLY=$cfg $PIN perf stat -x, \
              -e L1-dcache-loads,L1-dcache-load-misses ./mm 1 "$n" 2>&1 >/dev/null)
    loads=$(echo "$stats"  | awk -F, '$3 ~ /^L1-dcache-loads/       {print $1}')
    misses=$(echo "$stats" | awk -F, '$3 ~ /^L1-dcache-load-misses/ {print $1}')
    line=$(awk -v n="$n" -v l="$loads" -v m="$misses" -v i="$impl" -v t="$tile" 'BEGIN{
      n3 = n*n*n
      if (l+0 > 0) printf "%d,%s,%d,%s,%s,%.4f,%.4f,%.4f", n,i,t,l,m,l/n3,m/n3,m/l
      else         printf "%d,%s,%d,%s,%s,NA,NA,NA", n,i,t,l,m }')
    echo "$line" | tee -a "$OUT"
  done
done
echo "Done. Results in $OUT"
