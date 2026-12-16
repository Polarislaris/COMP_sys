# Cache Performance Analysis: Effects of Memory Access Patterns and Stride on Cache Behavior

[中文版](README.zh-CN.md) · COMP 554 Project 1 · Cache Break

On Rice CLEAR's **agate** node, shuffled unit-stride loads took about 46% longer at 40 KiB than at 32 KiB on both dates. The L1 transition remained visible even as absolute times changed between runs.

[Reproduce the plots](#reproduce) · [Baseline results](results_agate.csv) · [Repeat statistics](raw/repeat/summary.csv)

## 1. Experimental design

Each 8-byte node stores a pointer to the next node. The benchmark selects every node at stride 1 or every eighth node at stride 8, then links the selected nodes into a cycle in sequential or shuffled order. Each load depends on the preceding load. With shuffling enabled, stride determines which nodes participate. The distance between consecutive loads varies.

| Access pattern | Shuffle | Stride (nodes) | Baseline time at 256 MiB (ns/access) |
|---|---:|---:|---:|
| **S1** · Sequential | 0 | 1 | 1.19 |
| **R1** · Random | 1 | 1 | 104.38 |
| **S8** · Sequential | 0 | 8 | 8.75 |
| **R8** · Random | 1 | 8 | 120.04 |

Each configuration covers 64 array sizes from 5 KiB to 256 MiB. At each size, the benchmark runs 10 trials of 1,000,000 pointer loads from the same starting node. Timing excludes cycle construction. Dividing elapsed time by the number of loads and converting to nanoseconds gives the average time per access. For one million loads, this equals elapsed seconds multiplied by 1,000.

The baseline records the fastest of 10 trials. The repeat run retains all 10 measurements. Both runs used GCC with `-O3`.

We adapted the course benchmark `check_size_with_shuffle.c` to use a single-pointer `Node` structure, command-line arguments, allocation checks, and a volatile variable that preserves the result of the timed loop. We also adjusted the Fisher–Yates shuffle so that the current index is eligible for selection. The repeat version writes the samples after each set of 10 trials.

## 2. Files and data

| File | Purpose |
|---|---|
| [cache.c](cache.c), [run.sh](run.sh), [Makefile](Makefile) | Build and run all four configurations with strides 1 and 8. |
| [raw/baseline](raw/baseline) | December 11 baseline timings, machine information, and original run files. The archived script requires an explicit `8` argument to reproduce both strides. |
| [results_agate.csv](results_agate.csv) | One row per array size with four baseline times and the random-to-sequential time ratio for each stride. |
| [raw/repeat/trials.csv](raw/repeat/trials.csv) | December 15 measurements. Each row records the shuffle flag, stride, array size in bytes, trial number, and elapsed seconds. |
| [raw/repeat/summary.csv](raw/repeat/summary.csv) | Minimum, mean, median, maximum, sample standard deviation, and coefficient of variation for 256 groups. |
| [summarize.py](summarize.py), [plot.py](plot.py) | Validate trial records, compute summary statistics, and generate plots. |
| [figs](figs) | PNG previews and vector PDFs. |

## 3. Results

### 3.1 Cache boundaries

| [Fig. 1 · Sequential · PDF](figs/seq.pdf) | [Fig. 2 · Shuffled · PDF](figs/random.pdf) |
|:---:|:---:|
| ![Fig. 1 · Sequential](figs/seq.png) | ![Fig. 2 · Shuffled](figs/random.png) |

Figures 1 and 2 use identical logarithmic scales. The vertical lines mark per-instance capacities from the [baseline log](raw/baseline/machine_agate.txt) for the Intel Xeon E5-2640 v4. R1 rose from 3.37 to 4.91 ns between 32 and 40 KiB, consistent with **32 KiB L1d**. R8 rose over 224–384 KiB and 20–32 MiB, consistent with **256 KiB L2** and **25 MiB L3**. Main memory likely contributes more beyond L3. Timing alone cannot identify the level that served each load.

### 3.2 Access order, stride, and throughput

| [Fig. 3 · Random / sequential time · PDF](figs/order.pdf) | [Fig. 4 · Useful read rate · PDF](figs/rate.pdf) |
|:---:|:---:|
| ![Fig. 3 · Random / sequential time](figs/order.png) | ![Fig. 4 · Useful read rate](figs/rate.png) |

Figure 3 divides shuffled time by sequential time at equal stride. At 4 MiB, both stride-eight chains completed more than 15 cycles per trial. R8 took **3.69 times** as long as S8. Assuming 64-byte lines, each selected only one pointer per line. The advantage of regular access with little within-line reuse supports a role for stride prefetching. Page locality also changed, and we did not independently control the prefetcher.

Figure 4 converts time to decimal MB/s by dividing 8,000 by nanoseconds per load. R1 took about 3.35 ns over 5–28 KiB, yielding **2,388 MB/s** of useful pointer data. This dependent chain cannot measure peak DRAM bandwidth.

**Coverage matters.** Starting at node zero, one million S1 loads cover at most 7.63 MiB contiguously. S8 spans about 61.04 MiB. Shuffled chains can reach across the allocation. The 87.56× R1/S1 ratio at 256 MiB therefore reflects coverage and spatial locality as well as predictability.

### 3.3 Repeatability within and across runs

| [Fig. 5 · Within-run variation · PDF](figs/cv.pdf) | [Fig. 6 · Repeat / baseline minimum · PDF](figs/between.pdf) |
|:---:|:---:|
| ![Fig. 5 · Within-run variation](figs/cv.png) | ![Fig. 6 · Repeat / baseline minimum](figs/between.png) |

Figure 5 shows the sample standard deviation divided by the mean across ten trials as a percentage. Of 256 groups, 231 had a CV at or below 5%. The maximum was 23.73%. We use 5% as a descriptive reference. Each group reused a single cycle, so CV measures timing variation for a fixed ordering.

Figure 6 divides the December 15 minimum by the December 11 minimum at each size. The counts within ±10% of baseline were 64 for S1, 54 for S8, 23 for R1, and 39 for R8, out of 64 sizes each.

| Time at 256 MiB (ns/load) | Baseline min | Repeat min | Repeat median |
|---|---:|---:|---:|
| S1 | 1.19 | 1.19 | 1.21 |
| S8 | 8.75 | 6.86 | 7.16 |
| R1 | 104.38 | 166.73 | 186.98 |
| R8 | 120.04 | 108.16 | 109.39 |

R1 and R8 switched order between runs. The [repeat log](raw/repeat/machine_agate.txt) captures load before and after the run. Scheduling, frequency changes, and cache contention remain possible influences. Future trials could pin the thread, warm up the chain, and alternate the configuration order.

Additional overviews: [baseline timing](figs/cache.png) · [repeat variability](figs/variation.png).

<a id="reproduce"></a>

## 4. Reproduce the results

Run all commands from the `proj_1` directory.

### Regenerate the archived results locally

Use Python 3 and Matplotlib. In Windows PowerShell, run

~~~powershell
python -m pip install -r requirements.txt
python plot.py
~~~

The script reads both archived runs under `raw/` and rebuilds `results_agate.csv`, `raw/repeat/summary.csv`, and the plots in `figs/`. This step works offline once the dependencies are installed.

### Collect new measurements on Linux

The run script uses Bash, GCC, awk, and lscpu. Check the host name before starting. Use the script in the project root.

~~~bash
hostname
bash run.sh
~~~

Each run creates a separate directory under `runs/` containing machine information, source files, four files of minimum times, and `trials.csv`. A successful run prints `PASS 2560 trials`. Replace `RUN_DIR` below with the new directory name.

~~~bash
python3 summarize.py runs/RUN_DIR/trials.csv
~~~

The summary appears beside the input CSV. By default, `plot.py` uses only the archived data.

| GNU Make command | Action |
|---|---|
| `make` | Compile the benchmark. |
| `make test` | Compile and validate the archived repeat data. |
| `make run` | Collect new measurements. |
| `make plot` | Regenerate plots from the archived data. |

## 5. Reference

COMP/ELEC 425/554 course materials, *Cache Performance Analysis Overview* and the accompanying `check_size_with_shuffle.c` benchmark.

- J. L. Hennessy and D. A. Patterson, *Computer Architecture: A Quantitative Approach*, 6th ed., 2017.
- L. McVoy and C. Staelin, “lmbench: Portable Tools for Performance Analysis,” USENIX, 1996.
- W.-R. Gao et al., “wrBench: Comparing Cache Architectures and Coherency Protocols on ARMv8 Many-Core Systems,” 2023. [DOI](https://doi.org/10.1007/s11390-021-1251-x)
