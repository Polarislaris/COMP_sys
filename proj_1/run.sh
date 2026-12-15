#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C
mkdir -p runs
out=$(mktemp -d runs/run-$(date +%Y%m%d-%H%M%S)-XXXXXX)
cp cache.c run.sh "$out/"
gcc -std=c11 -O3 -Wall -Wextra cache.c -lm -o "$out/bench"
{ hostname; date -u; uptime; gcc --version; lscpu; } > "$out/system.txt"
echo 'shuffle,stride,bytes,trial,seconds' > "$out/cache.csv"
for stride in 1 8; do
    for shuffle in 0 1; do
        echo "Running shuffle=$shuffle stride=$stride"
        "$out/bench" "$shuffle" "$stride" >> "$out/cache.csv" 2> "$out/min_${shuffle}_${stride}.txt" || {
            tail "$out/min_${shuffle}_${stride}.txt"; exit 1
        }
    done
done
awk -F, 'NR>1 {if(NF!=5 || $5<=0 || seen[$1,$2,$3,$4]++) exit 1} END {if(NR!=2561)exit 1}' "$out/cache.csv"
uptime >> "$out/system.txt"
echo "PASS 2560 trials: $out"
