# COMP 554 Project 1 · Cache Break

[中文版](README.zh-CN.md)

How do access order and stride affect the time it takes to follow a pointer? We ran two experiments on the **agate** node of Rice CLEAR. The first measured how access time changed with array size. The second recorded every trial to quantify timing variability.

## 1. Experimental design

Each 8-byte node stores a pointer to the next node. The benchmark selects every first or eighth node, then links the selected nodes into a cycle in sequential or shuffled order. Each load depends on the preceding load. With shuffling enabled, stride determines which nodes participate. The distance between consecutive loads varies.

| Access pattern | Shuffle | Stride (nodes) | Baseline time at 256 MiB (ns/access) |
|---|---:|---:|---:|
| Sequential | 0 | 1 | 1.19 |
| Random | 1 | 1 | 104.38 |
| Sequential | 0 | 8 | 8.75 |
| Random | 1 | 8 | 120.04 |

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

### 3.1 Cache capacity and prefetching

![Sequential and random access times across array sizes for strides 1 and 8](figs/cache.png)

The [baseline machine information](raw/baseline/machine_agate.txt) identifies an Intel Xeon E5-2640 v4. Dashed lines mark the reported capacity of one cache instance. The two panels use different vertical scales.

- **L1 data cache.** At stride 1, random access time rose from 3.37 ns at 32 KiB to 4.91 ns at 40 KiB. This suggests an L1 data capacity near 32 KiB.
- **L2, L3, and main memory.** At stride 8, random access time rose sharply over 224–384 KiB and 20–32 MiB. These ranges agree with the reported 256 KiB L2 and 25 MiB shared L3 capacities. Beyond L3, main memory likely accounts for a growing share of the delay. Timing alone cannot identify which level served each load.
- **Spatial locality and prefetching.** Assuming 64-byte cache lines, sequential access at stride 1 uses eight pointers per line, while stride 8 uses one. Predictable access patterns may also help hardware prefetchers. We did not independently control prefetching, so the measurements cannot isolate its contribution.
- **Effective read rate.** Random access at stride 1 took about 3.35 ns per load over 5–28 KiB. At 8 bytes per load, that corresponds to about **2,388 MB/s** of useful pointer data. This measures the throughput of a dependent load chain and does not estimate peak DRAM bandwidth.

### 3.2 Repeatability and limitations

![Coefficient of variation across ten trials at each array size](figs/variation.png)

The [repeat run log](raw/repeat/machine_agate.txt) records system load before and after the run. We calculated the coefficient of variation (CV) as the sample standard deviation divided by the mean, expressed as a percentage. Of 256 groups, 231 had a CV at or below 5%. The highest CV was 23.73%. We used 5% as a descriptive reference. Each group reused the same cycle, so its CV measures timing variation for a fixed ordering.

Scheduling on a shared server, CPU frequency changes, compiler optimizations, and cache contention can all affect timing. Taking the minimum reduces the influence of occasional interruptions but favors the fastest trial. Future runs could pin the process to one core, warm up before timing, and alternate the configuration order.

**Allocated size and accessed data differ.** Each trial starts at the beginning of the cycle. At stride 1, one million sequential loads cover at most 7.63 MiB even when the array occupies 256 MiB. Random loads can span a much larger region. This difference limits how much of the observed timing gap we can attribute to prefetching.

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
