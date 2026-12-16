from pathlib import Path
import csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys, subprocess

# Rebuild the baseline from the four raw timing files.
root = Path(__file__).resolve().parent
data = root / "raw/baseline"
out = root / "figs"
out.mkdir(exist_ok=True)
x = [2 ** k * q for k in range(10, 26) for q in range(5, 9)]
ys = []
for shuffle in (0, 1):
    for stride in (1, 8):
        rows = (
            (data / f"shuffle{shuffle}_stride{stride}.txt").read_text().splitlines()[3:]
        )
        assert [int(r.split()[0]) for r in rows] == x
        y = [1000 * float(r.split()[1]) for r in rows]
        assert all(0 < v < 1e6 for v in y)
        ys.append(y)
with (root / "results_agate.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "bytes",
            "seq1_ns",
            "seq8_ns",
            "random1_ns",
            "random8_ns",
            "random_over_seq1",
            "random_over_seq8",
        ]
    )
    for n, a, b, c, d in zip(x, *ys):
        w.writerow([n] + [round(v, 5) for v in (a, b, c, d, c / a, d / b)])

fig, axes = plt.subplots(2, 1, figsize=(11, 7.6))
for i, ax in enumerate(axes):
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_ylim(1, 210 if i else 25)
    ticks = [1, 2, 4, 8, 16] + ([32, 64, 128] if i else [])
    ax.set_yticks(ticks)
    ax.set_yticklabels(ticks)
    ax.minorticks_off()
    ax.grid(axis="y", color="#e0e6eb")
    for j, color in enumerate(["#126986", "#cc502a"]):
        ax.plot(
            x,
            ys[2 * i + j],
            ".-",
            color=color,
            label=["Stride 1", "Stride 8"][j],
            lw=1.6,
        )
    for n, label in [
        (32768, "L1d  32 KiB"),
        (262144, "L2  256 KiB"),
        (25 * 2 ** 20, "L3  25 MiB"),
    ]:
        ax.axvline(n, color="#667788", ls="--", lw=1)
        ax.text(
            n * 1.08,
            0.92,
            label,
            transform=ax.get_xaxis_transform(),
            fontsize=9,
            color="#445566",
        )
    ax.set_xticks([2 ** k for k in range(13, 29, 2)])
    ax.set_xticklabels("8K 32K 128K 512K 2M 8M 32M 128M".split())
    ax.set_title(["Sequential access", "Random access"][i], loc="left", weight="bold")
    ax.set_ylabel("ns / access")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.legend(loc="upper left", bbox_to_anchor=(0, 0.88), frameon=False, ncol=2)
axes[1].set_xlabel("Allocated array size   (K = KiB, M = MiB)")
fig.suptitle(
    "Pointer chasing on Rice CLEAR   /   Intel Xeon E5-2640 v4",
    fontsize=15,
    weight="bold",
)
fig.text(
    0.08,
    0.02,
    "Dashed lines show reported capacity per cache instance. Each point is the minimum of 10 trials of 1 million accesses. Y ranges differ.",
    fontsize=9,
)
fig.tight_layout(rect=[0, 0.045, 1, 0.97])
fig.savefig(out / "cache.png", dpi=180)

fig.savefig(out / "cache.pdf", metadata={"CreationDate": None})
plt.close(fig)

plt.close(fig)

# Recompute all repeat statistics before comparing runs.
subprocess.run([sys.executable, str(root / "summarize.py")], check=True)
with (root / "raw/repeat/summary.csv").open() as f:
    rows = list(csv.DictReader(f))
fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
for i, ax in enumerate(axes):
    for stride, color in [("1", "#126986"), ("8", "#cc502a")]:
        subset = [r for r in rows if r["shuffle"] == str(i) and r["stride"] == stride]
        ax.plot(
            x,
            [float(r["cv_percent"]) for r in subset],
            ".-",
            color=color,
            label="Stride " + stride,
        )
    ax.set_xscale("log", base=2)
    ax.set_ylim(0, 26)
    ax.set_ylabel("Sample CV (%)")
    ax.set_title(["Sequential", "Random"][i], loc="left", weight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(ncol=2)
axes[1].set_xticks([2 ** k for k in range(13, 29, 2)])
axes[1].set_xticklabels("8K 32K 128K 512K 2M 8M 32M 128M".split())
axes[1].set_xlabel("Allocated array size (K = KiB, M = MiB)")
fig.suptitle("Timing variability across 10 trials per size | agate", weight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(out / "variation.png", dpi=160)
fig.savefig(out / "variation.pdf", metadata={"CreationDate": None})

plt.close(fig)

# Report figures 1-6, in publication order. Keep the two overview plots above.
with (root / "results_agate.csv").open() as f:
    baseline_rows = list(csv.DictReader(f))
repeat_rows = rows
plt.rcParams.update(
    {
        "font.size": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
    }
)
styles = ["#006995", "#cc5319", "#784095", "#188055"]


def start(y, log=False):
    global fig, ax
    fig, ax = plt.subplots(figsize=(3.45, 2.48))
    ax.set_xscale("log", base=2)
    ax.set_xticks([2 ** k for k in [13, 15, 18, 21, 24, 27]])
    ax.set_xticklabels("8K 32K 256K 2M 16M 128M".split())
    ax.set_xlabel("Allocated size (K = KiB, M = MiB)")
    ax.set_ylabel(y)
    ax.tick_params(labelsize=7)
    ax.grid(axis="y", alpha=0.25)
    if log:
        ax.set_yscale("log", base=2)
    ax.set_xlim(x[0], x[-1])


def draw(y, j, label):
    ax.plot(
        x,
        y,
        ["-o", "--s", "-^", "--D"][j],
        color=styles[j],
        ms=2.3,
        markevery=2,
        lw=1.15,
        label=label,
    )


def save(name, n=2):
    ax.legend(
        ncol=n,
        loc="lower center",
        bbox_to_anchor=(0.5, 1),
        frameon=False,
        fontsize=7.5,
        columnspacing=0.9,
        borderaxespad=0.1,
    )
    fig.tight_layout(pad=0.35)
    fig.savefig(out / (name + ".pdf"), metadata={"CreationDate": None})
    fig.savefig(out / (name + ".png"), dpi=300)
    plt.close(fig)


for k in ("seq", "random"):
    start("Time per load (ns)", True)
    for j, s in enumerate(("1", "8")):
        draw([float(r[k + s + "_ns"]) for r in baseline_rows], j, "Stride " + s)
    ax.set_ylim(1, 256)
    ticks = [1, 2, 4, 8, 16, 32, 64, 128]
    ax.set_yticks(ticks)
    ax.set_yticklabels(ticks)
    for n, l in zip([32768, 262144, 25 * 2 ** 20], ["32K", "256K", "25M"]):
        ax.axvline(n, color="#687780", ls=":", lw=0.9)
        ax.text(n, 215, l, fontsize=6.5, ha="center", va="top", backgroundcolor="white")
    save(k)
start("Random / sequential time", True)
for j, s in enumerate(("1", "8")):
    draw([float(r["random_over_seq" + s]) for r in baseline_rows], j, "Stride " + s)
ax.axhline(1, ls=":", color="black")
ticks = [0.5, 1, 2, 4, 8, 16, 32, 64]
ax.set_yticks(ticks)
ax.set_yticklabels(ticks)
save("order")
start("Useful read rate (MB/s)", True)
for j, s in enumerate(("1", "8")):
    draw([8000 / float(r["random" + s + "_ns"]) for r in baseline_rows], j, "R" + s)
ticks = [64, 128, 256, 512, 1024, 2048]
ax.set_yticks(ticks)
ax.set_yticklabels(ticks)
save("rate")
# CV uses only the second run. Between-run ratios use the minimum on both dates.
for mode in ["cv", "between"]:
    start("Sample CV (%)" if mode == "cv" else "Repeat / baseline minimum")
    for j, k in enumerate(["seq1", "seq8", "random1", "random8"]):
        rows = [r for r in repeat_rows if int(r["shuffle"]) == j // 2 and r["stride"] == k[-1]]
        assert [int(r["bytes"]) for r in rows] == x
        draw(
            [
                float(t["cv_percent"])
                if mode == "cv"
                else float(t["min_ns"]) / float(u[k + "_ns"])
                for t, u in zip(rows, baseline_rows)
            ],
            j,
            ["S1", "S8", "R1", "R8"][j],
        )
    ax.axhline(5 if mode == "cv" else 1, ls=":", color="black")
    ax.set_ylim(0, 25 if mode == "cv" else 2)
    save(mode, 4)

print("Saved six report figures and two overview plots in", out)
