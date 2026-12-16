# 缓存性能分析：访问模式和步长对缓存行为的影响

[English](README.md) · COMP 554 Project 1 · Cache Break

在 Rice CLEAR 的 **agate** 节点上，两轮实验都显示，随机步长 1 从 32 KiB 增至 40 KiB 时，每次访问耗时上升约 46%。即使两轮绝对耗时不同，仍能辨认出相同的 L1 缓存边界。

[复现图表](#reproduce) · [首轮结果](results_agate.csv) · [补测统计](raw/repeat/summary.csv)

## 1. 实验设计

每个节点占 8 B，保存下一个节点的地址。程序先挑选间隔为 stride 的节点，按顺序或打乱后的顺序连成一个环。下一次访问依赖上一次读出的地址。随机模式中，stride 决定候选节点的间距，实际相邻两次访问的地址差会变化。

| 配置 | Shuffle | Stride | 第一轮 256 MiB 时的 ns/access |
|---|---:|---:|---:|
| **S1** · Sequential | 0 | 1 | 1.19 |
| **R1** · Random | 1 | 1 | 104.38 |
| **S8** · Sequential | 0 | 8 | 8.75 |
| **R8** · Random | 1 | 8 | 120.04 |

每组扫描 5 KiB 到 256 MiB 的 64 个数组大小。每个大小从同一起点执行 10 次，每次追踪 1,000,000 个指针。计时不含建环过程。一次试验的平均访问耗时等于总秒数乘以 1,000，单位为 ns。第一轮报告 10 次中的最小值，第二轮另存全部计时。

程序改编自课程的 check_size_with_shuffle.c。使用单指针 Node、命令行参数和 volatile 结果变量，调整了 Fisher–Yates 交换的候选范围，加入分配失败检查。第二轮在各组计时结束后写入全部样本。两轮使用 GCC -O3。

## 2. 文件与数据

| 路径 | 内容 |
|---|---|
| [cache.c](cache.c)、[run.sh](run.sh)、[Makefile](Makefile) | 编译并采集四种配置，默认使用步长 1 和 8 |
| [raw/baseline](raw/baseline) | 12 月 11 日的四份原始最短时间、机器信息和第一轮程序。目录内的旧脚本需显式传入 8 |
| [results_agate.csv](results_agate.csv) | 第一轮每行一个数组大小，四种耗时及同一步长下随机与顺序的耗时比 |
| [raw/repeat/trials.csv](raw/repeat/trials.csv) | 12 月 15 日补测。每行记录 shuffle、stride、数组字节数、试验序号和秒数 |
| [raw/repeat/summary.csv](raw/repeat/summary.csv) | 256 组最小值、均值、中位数、最大值、样本标准差和变异系数 |
| [summarize.py](summarize.py)、[plot.py](plot.py) | 校验记录、汇总及绘图 |
| [figs](figs) | PNG 预览和 PDF 矢量图 |

## 3. 实验结果

### 3.1 容量边界

| [图 1 · 顺序访问 · PDF](figs/seq.pdf) | [图 2 · 随机访问 · PDF](figs/random.pdf) |
|:---:|:---:|
| ![图 1 · 顺序访问](figs/seq.png) | ![图 2 · 随机访问](figs/random.png) |

图 1 和图 2 使用相同的对数坐标。竖线对应[首轮机器记录](raw/baseline/machine_agate.txt)中 Intel Xeon E5-2640 v4 的单实例容量。R1 在 32–40 KiB 从 3.37 增至 4.91 ns。R8 在 224–384 KiB 和 20–32 MiB 两段上升，分别与 **32 KiB L1d、256 KiB L2 和 25 MiB L3** 的分层结构相符。超过 L3 后主存的影响逐渐增加。仅凭耗时无法确定每次访问命中了哪一层。

### 3.2 访问顺序、步长与读取速率

| [图 3 · 随机与顺序耗时比 · PDF](figs/order.pdf) | [图 4 · 有效读取速率 · PDF](figs/rate.pdf) |
|:---:|:---:|
| ![图 3 · 随机与顺序耗时比](figs/order.png) | ![图 4 · 有效读取速率](figs/rate.png) |

图 3 按相同步长计算随机与顺序的耗时比。4 MiB 时，步长 8 的两条链都完整遍历了 15 次以上，R8 的耗时是 S8 的 **3.69 倍**。按 64 B 缓存行计算，每行只取一个指针，因此即便行内复用很少，规律访问仍有优势。这为步长预取提供了间接证据。实验没有单独控制预取器，页局部性也会影响结果。

图 4 用 8,000 除以每次访问的纳秒数，得到十进制 MB/s。R1 在 5–28 KiB 约为 3.35 ns，即 **2,388 MB/s**。该值衡量单条依赖链消耗的有效指针数据，不能代表 DRAM 峰值带宽。

**分配大小与访问范围有差别。** 每次从节点 0 开始，S1 的一百万次访问最多连续覆盖 7.63 MiB，S8 跨度约为 61.04 MiB。随机链可遍及整个分配区。因此，256 MiB 时 R1/S1 的 87.56 倍差距还包含覆盖范围与空间局部性的影响。

### 3.3 轮内波动与跨轮复现

| [图 5 · 轮内变异系数 · PDF](figs/cv.pdf) | [图 6 · 两轮最短耗时比 · PDF](figs/between.pdf) |
|:---:|:---:|
| ![图 5 · 轮内变异系数](figs/cv.png) | ![图 6 · 两轮最短耗时比](figs/between.png) |

图 5 按十次测量的样本标准差除以均值计算 CV。256 组中有 231 组 CV 不超过 5%，最高为 23.73%。5% 仅作描述性参考。每组复用同一个访问环，因此只反映固定排列下的计时波动。

图 6 将 12 月 15 日的最短时间除以 12 月 11 日同配置的最短时间。S1、S8、R1、R8 分别有 64、54、23、39 个测点在首轮数值的 ±10% 以内。

| 256 MiB 下的耗时（ns/次） | 首轮最小值 | 补测最小值 | 补测中位数 |
|---|---:|---:|---:|
| S1 | 1.19 | 1.19 | 1.21 |
| S8 | 8.75 | 6.86 | 7.16 |
| R1 | 104.38 | 166.73 | 186.98 |
| R8 | 120.04 | 108.16 | 109.39 |

两轮中 R1 和 R8 的快慢顺序发生反转。[补测日志](raw/repeat/machine_agate.txt)记录了运行前后的负载，无法排除调度、频率变化或共享缓存竞争。后续可固定 CPU 核心、预热并交替运行各配置。

保留的综合图：[首轮耗时](figs/cache.png) · [补测波动](figs/variation.png)。

<a id="reproduce"></a>

## 4. 如何复现

以下命令都在 proj_1 目录执行。

### 本地重新生成已收录的结果

使用 Python 3 和 Matplotlib。在 Windows PowerShell 中运行

~~~powershell
python -m pip install -r requirements.txt
python plot.py
~~~

脚本从 raw 中的两轮数据重建 results_agate.csv、raw/repeat/summary.csv 和 figs。无需连接服务器。

### 在 Linux 上重新采集

需要 Bash、GCC、awk 和 lscpu。先用 hostname 核对节点。运行根目录的脚本

~~~bash
hostname
bash run.sh
~~~

每次会在 runs 下新建独立目录，保留机器信息、源码、四份最短时间及 trials.csv。成功时打印 PASS 2560 trials。复制该次目录的实际路径替换下方 RUN_DIR，再生成该次的统计表

~~~bash
python3 summarize.py runs/RUN_DIR/trials.csv
~~~

新汇总保存在输入 CSV 旁边。plot.py 默认只使用归档数据。若安装了 GNU Make，可用 make 编译、make test 编译并检查归档补测数据、make run 采集、make plot 重新绘图。

## 5. 参考材料

COMP/ELEC 425/554 课程讲义 *Cache Performance Analysis Overview* 及配套程序 check_size_with_shuffle.c。

- J. L. Hennessy and D. A. Patterson, *Computer Architecture: A Quantitative Approach*, 6th ed., 2017.
- L. McVoy and C. Staelin, “lmbench: Portable Tools for Performance Analysis,” USENIX, 1996.
- W.-R. Gao et al., “wrBench: Comparing Cache Architectures and Coherency Protocols on ARMv8 Many-Core Systems,” 2023. [DOI](https://doi.org/10.1007/s11390-021-1251-x)
