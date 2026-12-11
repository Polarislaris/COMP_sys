"""Plot results from mm.c.  Usage: python3 plot.py results_xxx.csv
Produces:
  fig1_ns_per_iter.png  - ns per inner-loop iteration vs n (like the lecture slide)
  fig2_speedup.png      - speedup vs ijk for every config vs n
  fig3_n512_bar.png     - speedup at n = 512 (original proposal design)
"""
import csv
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

path = sys.argv[1] if len(sys.argv) > 1 else "results.csv"
data = defaultdict(list)  # label -> [(n, ns_per_iter, speedup)]
with open(path) as f:
    for row in csv.DictReader(f):
        label = row["impl"] if row["tile"] == "0" else f"tiled T={row['tile']}"
        data[label].append((int(row["n"]), float(row["ns_per_iter"]), float(row["speedup_vs_ijk"])))

order = ["jki", "kji", "ijk", "jik", "kij", "ikj", "tiled T=16", "tiled T=32", "tiled T=64"]
style = {"jki": "r-o", "kji": "r--s", "ijk": "b-o", "jik": "b--s",
         "kij": "g-o", "ikj": "g--s",
         "tiled T=16": "m-^", "tiled T=32": "k-^", "tiled T=64": "c-^"}

for idx, (fname, title, ylabel) in enumerate([
        ("fig1_ns_per_iter.png", "Time per inner-loop iteration", "ns / iteration (time / n^3)"),
        ("fig2_speedup.png", "Speedup relative to ijk", "Speedup (T_ijk / T_impl)")]):
    plt.figure(figsize=(8, 5))
    for label in order:
        pts = sorted(data.get(label, []))
        if pts:
            plt.plot([p[0] for p in pts], [p[1 + idx] for p in pts], style[label], label=label, ms=4)
    plt.xlabel("Matrix size n"); plt.ylabel(ylabel); plt.title(title)
    plt.grid(alpha=0.3); plt.legend(ncol=3, fontsize=8); plt.tight_layout()
    plt.savefig(fname, dpi=150); print("saved", fname)

labels = [l for l in order if any(p[0] == 512 for p in data.get(l, []))]
if labels:
    vals = [next(p[2] for p in data[l] if p[0] == 512) for l in labels]
    plt.figure(figsize=(8, 4))
    plt.bar(labels, vals, color="steelblue")
    plt.axhline(1.0, color="gray", ls="--")
    plt.ylabel("Speedup vs ijk"); plt.title("n = 512")
    plt.xticks(rotation=30); plt.tight_layout()
    plt.savefig("fig3_n512_bar.png", dpi=150); print("saved fig3_n512_bar.png")
