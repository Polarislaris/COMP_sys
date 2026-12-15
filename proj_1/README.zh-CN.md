# COMP 554 Project 1 · Cache Break

在 Rice CLEAR 的 agate 节点上，用指针追踪比较访问顺序和步长对每次访问耗时的影响。两轮实验均已完成。第一轮用于分析缓存容量，第二轮保留每次计时，检验测量的稳定性。

## 1. 实验设计

每个节点占 8 B，保存下一个节点的地址。程序先挑选间隔为 stride 的节点，按顺序或打乱后的顺序连成一个环。下一次访问依赖上一次读出的地址。随机模式中，stride 决定候选节点的间距，实际相邻两次访问的地址差会变化。

| 配置 | Shuffle | Stride | 第一轮 256 MiB 时的 ns/access |
|---|---:|---:|---:|
| Sequential | 0 | 1 | 1.19 |
| Random | 1 | 1 | 104.38 |
| Sequential | 0 | 8 | 8.75 |
| Random | 1 | 8 | 120.04 |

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

## 3. 主要结果

### 3.1 缓存容量与预取

![两种访问模式的访问耗时](figs/cache.png)

[第一轮机器信息](raw/baseline/machine_agate.txt) 显示处理器为 Intel Xeon E5-2640 v4。虚线标明每个缓存实例的硬件容量。两幅图纵轴范围不同。

- 随机步长 1 从 32 KiB 的 3.37 ns 升至 40 KiB 的 4.91 ns，支持 L1 数据缓存约 32 KiB 的估计。
- 随机步长 8 在 224–384 KiB 和 20–32 MiB 两段明显上升，与 L2 256 KiB 和共享 L3 25 MiB 相符。超过 L3 后，随机访问中主存的影响逐渐增强。仅凭耗时无法精确区分每次访问的命中层级。
- 顺序模式便于硬件预取。按 64 B 缓存行计算，步长 1 可用到一行中的 8 个指针，步长 8 只用 1 个。空间局部性和预取都可能贡献性能差异，本实验没有单独控制预取器。
- 随机步长 1 在 5–28 KiB 的稳定区间约为 3.35 ns/access。按每次读取 8 B 计算，有效读取速率约为 2,388 MB/s。该指标无法代表峰值 DRAM 带宽。

### 3.2 重复性与限制

![第二轮变异系数](figs/variation.png)

[第二轮机器信息](raw/repeat/machine_agate.txt) 记录了运行前后负载。变异系数 CV 为样本标准差除以均值，再乘以 100%。256 组中有 231 组 CV 不超过 5%，最高为 23.73%。5% 仅用作描述性参考。每组复用同一个访问环，反映同一排列下的计时波动。

共享服务器的调度、CPU 频率、编译优化和其他进程的缓存占用均可能影响结果。取最短时间可减少偶发停顿的影响，也会偏向最快一次。可在后续实验中固定核心、预热并交替配置顺序。

横轴是分配的数组大小。每轮从头开始，顺序步长 1 最多遍历约 7.63 MiB，即使数组分配了 256 MiB。随机访问可分散在更大的范围。因此大数组的时间比不能直接当作预取加速比。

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
