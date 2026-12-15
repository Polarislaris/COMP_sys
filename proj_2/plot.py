"""Make the report figures from the experiment CSVs.

Usage:  python3 plot.py [host]        (default host = pyrite)

Reads (missing optional files are skipped):
  results_<host>.csv        main sweep, -O2              (required)
  results_large_<host>.csv  n = 1000..1500, -O2          (optional)
  results_O0_<host>.csv     -O0 runs                     (optional)
  perf_<host>.csv           perf L1 misses               (optional)

Writes figs/*.png and figs/*.pdf (PDF for the report) and figs/table1_summary.csv.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HOST = sys.argv[1] if len(sys.argv) > 1 else "pyrite"
OUTDIR = "figs"
os.makedirs(OUTDIR, exist_ok=True)

# ---------- style ----------
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, GREEN, RED, VIOLET, ORANGE = "#257de0", "#008a17", "#ec4647", "#6a4ce2", "#f47230"
plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "legend.fontsize": 8, "lines.linewidth": 1.5,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})

# Color = loop-order family, line style = which member of the family.
STYLE = {
    "ijk":          dict(color=BLUE,   ls="-",  marker="o"),
    "jik":          dict(color=BLUE,   ls="--", marker="s"),
    "ikj":          dict(color=GREEN,  ls="-",  marker="o"),
    "kij":          dict(color=GREEN,  ls="--", marker="s"),
    "jki":          dict(color=RED,    ls="-",  marker="o"),
    "kji":          dict(color=RED,    ls="--", marker="s"),
    "tiled_ijk 16": dict(color=VIOLET, ls=":",  marker="v"),
    "tiled_ijk 32": dict(color=VIOLET, ls="-",  marker="^"),
    "tiled_ijk 64": dict(color=VIOLET, ls="--", marker="D"),
    "tiled_ikj 16": dict(color=ORANGE, ls=":",  marker="v"),
    "tiled_ikj 32": dict(color=ORANGE, ls="-",  marker="^"),
    "tiled_ikj 64": dict(color=ORANGE, ls="--", marker="D"),
}
CONV = ["ijk", "jik", "ikj", "kij", "jki", "kji"]
TILED = [k for k in STYLE if k.startswith("tiled")]
ALL = CONV + TILED


def nice(key):
    return key.replace("tiled_ijk ", "tiled-ijk T=").replace("tiled_ikj ", "tiled-ikj T=")


def is_pow2(n):
    return n & (n - 1) == 0


def load(path):
    """-> {config_key: {n: row}}"""
    data = {}
    if not os.path.exists(path):
        return data
    with open(path) as f:
        for r in csv.DictReader(f):
            key = r["impl"] if r["tile"] == "0" else f"{r['impl']} {r['tile']}"
            data.setdefault(key, {})[int(r["n"])] = r
    return data


def merge(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            out.setdefault(k, {}).update(v)
    return out


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUTDIR, f"{name}.{ext}"))
    plt.close(fig)
    print("saved", os.path.join(OUTDIR, name + ".png"))


def line(ax, d, keys, field, skip_pow2=True):
    for k in keys:
        if k not in d:
            continue
        ns = sorted(n for n in d[k] if not (skip_pow2 and is_pow2(n)))
        ax.plot(ns, [float(d[k][n][field]) for n in ns], label=nice(k), ms=4, **STYLE[k])


main = load(f"results_{HOST}.csv")
if not main:
    sys.exit(f"results_{HOST}.csv not found")
large = load(f"results_large_{HOST}.csv")
o0 = load(f"results_O0_{HOST}.csv")
perf = load(f"perf_{HOST}.csv")
o2 = merge(main, large)
present = [k for k in ALL if k in o2]

# ---------- Fig 1: loop orders, time per iteration vs n ----------
fig, ax = plt.subplots(figsize=(6, 3.6))
line(ax, o2, CONV, "ns_per_iter")
ax.set_xlabel("Matrix size n")
ax.set_ylabel("Time per inner-loop iteration (ns)")
ax.set_title("Conventional loop orders (-O2; powers of two omitted, see Fig. 5)")
ax.set_ylim(bottom=0)
ax.legend(ncol=3)
save(fig, "fig1_loop_orders")

# ---------- Fig 2: measured L1 misses per iteration vs n ----------
if perf:
    fig, ax = plt.subplots(figsize=(6, 3.8))
    keys = CONV + ["tiled_ijk 32", "tiled_ikj 32"]
    line(ax, perf, keys, "misses_per_iter")
    for k in keys:  # powers of two as hollow markers, not joined
        if k in perf:
            ns = sorted(n for n in perf[k] if is_pow2(n))
            ax.plot(ns, [float(perf[k][n]["misses_per_iter"]) for n in ns], ls="none",
                    marker="o", ms=7, mfc="none", mec=STYLE[k]["color"], mew=1.2)
    ax.plot([], [], ls="none", marker="o", ms=7, mfc="none", mec=INK2, label="n = 256/512/1024")
    xmax = max(n for k in perf for n in perf[k])
    for y, txt, ls, va in [(2.0, "theory 2.0 (jki/kji)", "--", "center"),
                           (1.25, "lecture 1.25 (ijk/jik)", ":", "bottom"),
                           (1.125, "64 B-line 1.125 (ijk/jik)", "--", "top"),
                           (0.5, "lecture 0.5 (ikj/kij)", ":", "center"),
                           (0.125, "64 B-line 0.125 (ikj/kij)", "--", "center")]:
        ax.axhline(y, color=INK2, lw=0.8, ls=ls, zorder=0)
        ax.text(xmax * 1.07, y, txt, color=INK2, fontsize=7, va=va)
    ax.set_xlim(right=xmax * 1.05)
    ax.set_yscale("log")
    ax.set_xlabel("Matrix size n")
    ax.set_ylabel("L1 load misses per iteration (perf)")
    ax.set_title("Measured vs. predicted L1 misses")
    ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.08))
    save(fig, "fig2_l1_misses")

# ---------- Fig 3: tiling, time per iteration vs n ----------
fig, ax = plt.subplots(figsize=(6, 3.6))
line(ax, o2, ["ijk", "ikj"] + TILED, "ns_per_iter")
ax.set_xlabel("Matrix size n")
ax.set_ylabel("Time per inner-loop iteration (ns)")
ax.set_title("Tiled vs. untiled (-O2; powers of two omitted)")
ax.set_ylim(bottom=0)
ax.legend(ncol=3)
save(fig, "fig3_tiling_vs_n")

# ---------- Fig 4: n = 750, time and misses side by side (two charts, no dual axis) ----------
N_REP = 750
keys = [k for k in present if N_REP in o2[k]]
fig, axes = plt.subplots(1, 2 if perf else 1, figsize=(7.2, 3.2), squeeze=False)
ax = axes[0][0]
vals = [float(o2[k][N_REP]["ns_per_iter"]) for k in keys]
ax.barh([nice(k) for k in keys], vals, color=[STYLE[k]["color"] for k in keys], height=0.7)
for i, v in enumerate(vals):
    ax.text(v, i, f" {v:.2f}", va="center", fontsize=7, color=INK)
ax.invert_yaxis()
ax.set_xlabel("ns per iteration")
ax.set_title(f"(a) Time, n = {N_REP}")
ax.grid(axis="y", visible=False)
if perf:
    ax = axes[0][1]
    pk = [k for k in keys if k in perf and N_REP in perf[k]]
    vals = [float(perf[k][N_REP]["misses_per_iter"]) for k in pk]
    ax.barh([nice(k) for k in pk], vals, color=[STYLE[k]["color"] for k in pk], height=0.7)
    for i, v in enumerate(vals):
        ax.text(v, i, f" {v:.3f}", va="center", fontsize=7, color=INK)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlabel("L1 misses per iteration (log)")
    ax.set_title(f"(b) L1 misses, n = {N_REP}")
    ax.grid(axis="y", visible=False)
fig.tight_layout()
save(fig, "fig4_time_vs_misses_n750")

# ---------- Fig 5: power-of-two conflict misses ----------
# light = ordinary n, dark = power of two; hatch marks the larger neighbour
LIGHT, DARK = "#84b9f3", "#0f4a96"
NS = [(500, LIGHT, None), (512, DARK, None), (550, LIGHT, "////")]
keys = [k for k in present if all(n in o2[k] for n, _, _ in NS)]
fig, axes = plt.subplots(1, 2 if perf else 1, figsize=(7.2, 3.6), squeeze=False)
ax = axes[0][0]
w = 0.27
for j, (n, col, hatch) in enumerate(NS):
    xs = [i + (j - 1) * w for i in range(len(keys))]
    ax.bar(xs, [float(o2[k][n]["ns_per_iter"]) for k in keys], width=w * 0.92, color=col,
           hatch=hatch, edgecolor="white", linewidth=0, label=f"n = {n}")
ax.set_xticks(range(len(keys)))
ax.set_xticklabels([nice(k) for k in keys], rotation=60, ha="right", fontsize=7)
ax.set_ylabel("ns per iteration")
ax.set_title("(a) Time: 500 vs 512 vs 550")
ax.grid(axis="x", visible=False)
ax.legend(ncol=3, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.08))
if perf:
    ax = axes[0][1]
    pairs = [(500, 512), (1000, 1024)]
    pk = [k for k in keys if k in perf and all(n in perf[k] for p in pairs for n in p)]
    bars = [(500, LIGHT, None), (512, DARK, None), (1000, LIGHT, "////"), (1024, DARK, "////")]
    w = 0.2
    for j, (n, col, hatch) in enumerate(bars):
        xs = [i + (j - 1.5) * w for i in range(len(pk))]
        ax.bar(xs, [float(perf[k][n]["misses_per_iter"]) for k in pk], width=w * 0.92,
               color=col, hatch=hatch, edgecolor="white", linewidth=0, label=f"n = {n}")
    ax.set_yscale("log")
    ax.set_xticks(range(len(pk)))
    ax.set_xticklabels([nice(k) for k in pk], rotation=60, ha="right", fontsize=7)
    ax.set_ylabel("L1 misses per iteration (log)")
    ax.set_title("(b) L1 misses: powers of two vs neighbours")
    ax.grid(axis="x", visible=False)
    ax.legend(ncol=4, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.08))
fig.tight_layout()
save(fig, "fig5_power_of_two")

# ---------- Fig 6: -O0 vs -O2 speedup ----------
o0_ns = sorted({n for k in o0 for n in o0[k] if not is_pow2(n) and all(n in o2.get(c, {}) for c in o0)})
if o0_ns:
    n6 = o0_ns[-1]
    keys = [k for k in present if k in o0 and n6 in o0[k]]
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    w = 0.38
    for j, (src, name, col) in enumerate([(o2, "-O2", BLUE), (o0, "-O0", ORANGE)]):
        xs = [i + (j - 0.5) * w for i in range(len(keys))]
        ax.bar(xs, [float(src[k][n6]["speedup_vs_ijk"]) for k in keys], width=w * 0.92,
               color=col, label=name)
    ax.axhline(1.0, color=INK2, lw=0.8, ls="--")
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels([nice(k) for k in keys], rotation=60, ha="right", fontsize=7)
    ax.set_ylabel("Speedup vs ijk (same -O level)")
    ax.set_title(f"Effect of compiler optimization, n = {n6}")
    ax.grid(axis="x", visible=False)
    ax.legend()
    save(fig, "fig6_O0_vs_O2")
else:
    print("skip fig6: no -O0 data at a non-power-of-two n that is also in the -O2 sweep")

# ---------- Table 1: summary at n = 750 ----------
path = os.path.join(OUTDIR, "table1_summary.csv")
with open(path, "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["config", "ns_per_iter_O2", "speedup_O2", "l1_misses_per_iter",
                 "ns_per_iter_O0", "speedup_O0"])
    for k in present:
        r2 = o2[k].get(N_REP)
        if not r2:
            continue
        pm = perf.get(k, {}).get(N_REP)
        r0 = o0.get(k, {}).get(N_REP)
        wr.writerow([nice(k), r2["ns_per_iter"], r2["speedup_vs_ijk"],
                     pm["misses_per_iter"] if pm else "",
                     r0["ns_per_iter"] if r0 else "", r0["speedup_vs_ijk"] if r0 else ""])
print("saved", path)
