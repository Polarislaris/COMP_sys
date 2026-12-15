#!/usr/bin/env bash
# Broadwell-EP only. Run from the project directory on Pyrite.
# bash perf.sh --check | --full | --timing | SIZE [SIZE ...]
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C
unset MM_ONLY
mode=perf
case ${1:---check} in
  --check) mode=check; set -- ;;
  --full) set -- 100 200 250 256 300 400 500 512 600 750 1000 1024 ;;
  --timing) mode=timing; set -- 750 1000 1250 1500 ;;
esac
for n in "$@"; do
  [[ $n =~ ^[1-9][0-9]*$ ]] || { echo "Expected --check, --full, --timing or sizes" >&2; exit 2; }
done
core=${CORE:-0}
host=$(hostname -s)
mkdir -p reruns
out=$(mktemp -d "reruns/${host}_${mode}_$(date +%Y%m%d_%H%M%S)_XXXXXX")
echo "Output: $out"
trap 'echo "Stopped. Keep the diagnostics in $out" >&2' ERR
{
  date; hostname; uname -r; uptime
  lscpu | grep -E 'Model name|CPU family|^Model:|Hypervisor|^Vendor ID'
  taskset -pc $$
  echo "Selected CPU: $core"
  gcc --version | head -1
  sha256sum mm.c Makefile perf.sh
  if [[ $mode != timing ]]; then perf --version; fi
} | tee "$out/machine.txt"
if ! grep -Eq 'Model name:.*E5-2640[[:space:]]+v4' "$out/machine.txt"; then
  echo "Expected Xeon E5-2640 v4. Check CPU before using these raw events." >&2
  exit 1
fi
taskset -c "$core" true
gcc -O2 -std=c11 -Wall -Wextra -o "$out/mm" mm.c -lm
if [[ $mode == timing ]]; then
  # Same three repeats as the original large sweep. Keep each round separately.
  for round in 1 2 3; do
    file="$out/timing_$round.csv"
    uptime | tee -a "$out/machine.txt"
    taskset -c "$core" "$out/mm" 3 "$@" > "$file"
    awk -F, 'NR>1 && $9!="PASS"{bad=1} $2=="jki" || $2=="kji"{print}
             END{exit (bad || NR!=49)}' "$file"
  done
  echo "Completed: $out"
  exit 0
fi

# Intel Broadwell-X: retired load uops, retired L1-miss load uops, L1D replacements.
# Group the events so all three cover the same interval. Counts include process setup.
events='{r81d0,r08d1,r0151}:u'
csv="$out/perf_${host}.csv"
echo 'n,impl,tile,l1_loads,l1_misses,loads_per_iter,misses_per_iter,miss_rate,l1_replacements,replacements_per_iter' | tee "$csv"
measure() {
  local n=$1 cfg=$2 tile=0 raw
  [[ $cfg != *:* ]] || tile=${cfg##*:}
  raw="$out/${n}_${cfg/:/_}.stat"
  if ! MM_ONLY="$cfg" taskset -c "$core" perf stat -x, -o "$raw" -e "$events" \
       "$out/mm" 1 "$n" > "$raw.mm"; then
    cat "$raw" >&2
    return 1
  fi
  [[ $mode != check ]] || cat "$raw"
  awk -F, -v n="$n" -v impl="${cfg%%:*}" -v tile="$tile" '
    /^#/ || NF<3 {next}
    {
      e=tolower($3); sub(/:.*/, "", e); sub(/^r0+/, "r", e)
      if(e!="r81d0" && e!="r8d1" && e!="r151") next
      if(++seen[e]!=1 || $1!~/^[0-9]+$/ || ($5!="" && $5+0<99.9)) bad=1
      count[e]=$1
    }
    END {
      l=count["r81d0"]; m=count["r8d1"]; r=count["r151"]
      if(bad || l+0<=0 || m=="" || r=="") {
        print "Check unsupported, missing or multiplexed events in " FILENAME > "/dev/stderr"; exit 1
      }
      if(m+0>l+0) print "WARNING: retired misses exceed loads in " FILENAME > "/dev/stderr"
      k=n*n*n
      printf "%d,%s,%d,%s,%s,%.6f,%.6f,%.6f,%s,%.6f\n", n,impl,tile,l,m,l/k,m/k,m/l,r,r/k
    }' "$raw" | tee -a "$csv"
}
if [[ $mode == check ]]; then
  measure 512 jki
  # Compare the generic alias with replacements in the same execution.
  MM_ONLY=jki taskset -c "$core" perf stat -o "$out/alias.stat" \
    -e '{L1-dcache-load-misses,r0151}:u' "$out/mm" 1 512 > "$out/alias.mm"
  cat "$out/alias.stat"
  for cfg in ijk ikj tiled_ijk:32; do measure 750 "$cfg"; done
else
  for n in "$@"; do
    for cfg in ijk jik ikj kij jki kji tiled_ijk:{16,32,64} tiled_ikj:{16,32,64}; do
      measure "$n" "$cfg"
    done
  done
fi
echo "Completed: $csv"
