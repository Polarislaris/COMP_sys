#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
second=${1:-0}
case "$second" in 0|8) ;; *) echo "Usage: bash run.sh [0|8]" >&2; exit 2;; esac
mkdir -p results
out=$(mktemp -d results/run-$(date +%Y%m%d-%H%M%S)-XXXXXX)
echo "Output: $out"
gcc -std=c11 -O3 -Wall -Wextra cache.c -lm -o "$out/cache"
{ hostname; date -u; gcc --version; lscpu; } > "$out/system.txt"
cp cache.c run.sh "$out/"
for stride in 1 "$second"; do
    for shuffle in 0 1; do
        file="$out/shuffle${shuffle}_stride${stride}.txt"
        echo "Running $file"
        "$out/cache" "$shuffle" "$stride" > "$file"
        awk 'NR>3 && (NF!=2 || $2<=0) {exit 1} END {if(NR!=67) exit 1}' "$file" || {
            echo "Check incomplete or invalid timing data in $file" >&2
            exit 1
        }
    done
done
echo "Completed four runs in $out"
