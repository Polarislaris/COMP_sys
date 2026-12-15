# COMP 554 Project 2：Tiling Matrix Multiplication

研究**循环顺序（loop order）**和**分块（tiling）**这两种方法对矩阵乘法性能的影响，并解释性能差异和 CPU cache 的关系。

> 状态：代码已完成，本地测过正确性；正式实验结果还没有跑（见[如何在学校服务器上跑实验](#4-如何在学校服务器上跑实验)）。

---

## 1. 实验在研究什么

两个 n×n 矩阵相乘，计算量总是 O(n³)。但是 C 语言的数组按行存储（row-major），**访问内存的顺序不同，cache miss 的次数就不同**，速度可能差好几倍。

### 1.1 循环顺序与 spatial locality

三重循环 i、j、k 有 6 种排列方式。根据 inner loop 里每个数组是按行走（miss 率约 0.25）还是按列走（miss 率约 1.0），可以从理论上推出每次 inner loop 迭代的 miss 数：

| 循环顺序 | A | B | C | misses / iter | 预测 |
|---|---|---|---|---|---|
| kij / ikj | 0 | 0.25 | 0.25 | **0.5** | 最快 |
| ijk / jik | 0.25 | 1.0 | 0 | **1.25** | 居中 |
| jki / kji | 1.0 | 0 | 1.0 | **2.0** | 最慢 |

（假设 cache block 为 64 B，讲义按每块 4 个 double 估算。）

### 1.2 Tiling 与 temporal locality

把矩阵切成 T×T 的小块，一次只算一块，让同一批数据在 cache 里被多次复用。T 太小，循环开销大；T 太大，块放不进 cache。所以 T 存在一个合适的值。

### 1.3 主要对比

1. **6 种循环顺序之间**：实测快慢是否和理论 miss 数（0.5 < 1.25 < 2.0）一致？
2. **不同 tile size（16 / 32 / 64）之间**：哪个 T 在测试机器上最好？
3. **Tiled 与最好的循环顺序（kij/ikj）之间**：tiling 在调整循环顺序之外，还能不能再带来提升？
4. **随矩阵大小 n 的变化**（🆕 新增）：n 变大、数据放不进 L1/L2 之后，各实现之间的差距怎样拉开？

---

## 2. 实验设计

### 2.1 实现（共 12 种配置）

| # | 实现 | 循环顺序 | Tile size |
|---|---|---|---|
| 1 | Conventional（**baseline**） | ijk | – |
| 2 | Conventional | jik | – |
| 3 | Conventional | ikj | – |
| 4 | Conventional | kij | – |
| 5 | Conventional | jki | – |
| 6 | Conventional | kji | – |
| 7 | Tiled（块内 ijk） | ijk | 16×16 |
| 8 | Tiled（块内 ijk） | ijk | 32×32 |
| 9 | Tiled（块内 ijk） | ijk | 64×64 |
| 10 | 🆕 Tiled（块内 ikj） | ikj | 16×16 |
| 11 | 🆕 Tiled（块内 ikj） | ikj | 32×32 |
| 12 | 🆕 Tiled（块内 ikj） | ikj | 64×64 |

- 1–9 是 proposal 的设计（tiled 的块内用 ijk，和讲义第 12 页一致）。
- 10–12 是扩展：分块方式（外三层 ii/jj/kk 循环）和 7–9 完全一样，只是块内改用 ikj 顺序。用途是在**循环顺序相同**的前提下比较分块和不分块（tiled-ikj 对比 ikj），以及块内循环顺序对 tiling 效果的影响（tiled-ikj 对比 tiled-ijk）。

### 2.2 与 proposal 相比的改动

| 项目 | Proposal 原设计 | 现在的设计 |
|---|---|---|
| 矩阵大小 n | 固定 512×512 | 🆕 **扫描 n = 50, 100, 150, …, 750，外加 512**（和讲义 Core i7 图的范围一致） |
| 性能指标 | 运行时间、speedup | 运行时间、speedup，🆕 **加上 ns/iter = 时间 ÷ n³**，不同 n 之间可以直接比较 |
| Tiled 边界处理 | 只考虑 n 是 T 的倍数 | 🆕 用 `MIN()` 处理边缘块，任意 n 都能正确计算 |
| 编译器优化 | 未写明 | 🆕 正式实验用 `-O2`，另外提供 `-O0` 版用于对比 |
| Cache miss | 只做理论分析 | 🆕 用 `perf` 实测 L1 miss，和理论值对照 |
| Tiled 版本 | 块内 ijk | 🆕 加上块内 ikj 的扩展版本（见 2.1） |

其余部分和 proposal 一致：
- **输入数据**：A、B 用固定随机种子（`srand(554)`）生成 [0,1] 之间的随机 double，所有实现用完全相同的输入；C 每次运行前清零。
- **正确性**：每种实现的结果都和 ijk baseline 比较，最大相对误差 ≤ 1e-9 记为 PASS。
- **计时**：用 `clock_gettime(CLOCK_MONOTONIC)`，每种配置重复 `reps` 次（默认 5 次），取**中位数**（同时记录最小值）。初始化、清零 C、验证都**不计时**。
- **Speedup**：`Speedup = T_ijk / T_impl`，在同一个 n 下计算。


---

## 3. 文件说明

| 文件 | 作用 |
|---|---|
| `mm.c` | 主程序。包含 6 种循环顺序和两种 tiled 实现（块内 ijk / 块内 ikj），负责生成数据、计时、验证，结果以 CSV 格式输出到 stdout，进度信息输出到 stderr |
| `Makefile` | `make` 编译 `mm`（`-O2`）和 `mm_O0`（`-O0`）；`make test` 用小矩阵做快速正确性检查；`make clean` 删除编译产物 |
| `run.sh` | 一键运行正式实验：编译，记录机器信息（CPU、cache 大小、gcc 版本），运行，保存结果 |
| `perf.sh` | 🆕 用 Linux `perf` 实测每种配置的 L1 cache miss 次数，除以 n³ 得到每次迭代的 miss 数，和理论值对照 |
| `plot.py` | 读取所有 CSV，在 `figs/` 里生成报告用的图（PNG 和 PDF）和汇总表（需要 matplotlib） |
| `README.md` | 本文件 |

### `mm.c` 的命令行参数

```bash
./mm                     # 默认：5 次重复，n = 50,100,...,750 和 512
./mm 7                   # 7 次重复，默认的 n
./mm 5 256 512 1024      # 5 次重复，自定义 n
```

### 输出的 CSV 列

| 列 | 含义 |
|---|---|
| `n` | 矩阵大小 |
| `impl` | 实现名称（ijk、jik、…、tiled_ijk、tiled_ikj） |
| `tile` | tile size，0 表示不分块 |
| `median_s` / `min_s` | 运行时间的中位数 / 最小值（秒） |
| `ns_per_iter` | 中位数 ÷ n³，单位 ns，即每次 inner loop 迭代的时间 |
| `speedup_vs_ijk` | 相对于同一 n 下 ijk 的 speedup |
| `max_rel_err` | 和 ijk 结果比较的最大相对误差 |
| `verified` | PASS / FAIL |

### `plot.py` 生成的图

运行 `python3 plot.py pyrite`（参数是主机名），会读取 `results_pyrite.csv`、`results_large_pyrite.csv`、`results_O0_pyrite.csv`、`perf_pyrite.csv`，缺少的文件会自动跳过。

| 文件（在 `figs/` 里） | 内容 |
|---|---|
| `fig1_loop_orders` | 6 种循环顺序的 ns/iter 随 n 的变化（对应讲义的 Core i7 图；2 的幂单独放在图 5） |
| `fig2_l1_misses` | perf 实测的 L1 miss/iter 随 n 的变化，画出讲义理论值和按 64 B block 修正后的理论值；2 的幂用空心圆标出 |
| `fig3_tiling_vs_n` | tiled（块内 ijk / 块内 ikj，T=16/32/64）和 ijk、ikj 的 ns/iter 随 n 的变化 |
| `fig4_time_vs_misses_n750` | n=750 时各配置的时间和 miss 数并排对比（说明 miss 最少不一定最快） |
| `fig5_power_of_two` | 2 的幂的 conflict miss：时间（500/512/550）和 miss（500/512、1000/1024） |
| `fig6_O0_vs_O2` | -O0 和 -O2 下各配置相对 ijk 的 speedup |
| `table1_summary.csv` | n=750 的汇总表：ns/iter、speedup、miss、-O0 结果 |

---

## 4. 如何在学校服务器上跑实验

### 4.1 把代码传到服务器

二选一（把 `netid` 和服务器地址换成自己的，例如 Rice CLEAR：`ssh.clear.rice.edu`）：

```bash
# 方式 A：直接从 GitHub clone（在服务器上执行）
ssh netid@ssh.clear.rice.edu
git clone https://github.com/Polarislaris/COMP_sys.git
cd COMP_sys/proj_2

# 方式 B：从本地拷贝（在本地仓库根目录 COMP_sys/ 下执行）
scp -r ./proj_2 netid@ssh.clear.rice.edu:~/
ssh netid@ssh.clear.rice.edu
cd ~/proj_2
```

> 后面的命令都在服务器上的 `proj_2/` 文件夹里执行。用方式 A 时路径是 `~/COMP_sys/proj_2`，用方式 B 时是 `~/proj_2`。

### 4.2 编译和检查正确性

```bash
make test
```

所有行的最后一列都应该是 `PASS`。测试用到了 37、129 这类不是 T 倍数的 n，用来检查 tiled 的边界处理。

### 4.3 运行正式实验

```bash
uptime          # 先看服务器负载，load 低一点计时更准
./run.sh 5      # 5 次重复
```

运行完会生成两个文件：
- `results_<主机名>.csv`：实验数据
- `machine_<主机名>.txt`：CPU 型号、cache 大小、gcc 版本（写报告时要用）

完整跑一遍大约需要几分钟。如果服务器上有 `taskset`，脚本会自动把程序固定在一个 CPU 核上，减少计时噪声。

可选：对比编译器优化的影响

```bash
make mm_O0
./mm_O0 3 256 500 512 750 > results_O0_<主机名>.csv
```

大矩阵（可选）：

```bash
./mm 3 1000 1250 1500 > results_large_<主机名>.csv
```

### 4.3b 在 Pyrite 上复测 L1 事件和大矩阵耗时

在含有新版 `perf.sh`、`mm.c`、`Makefile` 的目录执行。脚本针对 Xeon E5-2640 v4，默认使用 CPU 0。若 CPU 0 不可用，给各命令加同一个 `CORE=可用编号`。每次输出到独立的 `reruns/` 子目录，不改原 CSV。先单独运行第一条，确认计数正常再继续。各实验串行运行。

```bash
bash perf.sh --check    # 4 个配置，在 jki 512 上额外比较通用事件与 replacement
bash perf.sh --full     # 原 12 个尺寸 × 12 种配置，各一次
bash perf.sh --timing   # -O2，750/1000/1250/1500，各 3 轮，每轮 3 次取中位数
```

`--check` 中查看原始计数是否有效，是否出现未支持、未计数、调度时间不足或 misses 超过 loads。另看 alias.stat 的两个事件计数是否接近。出错时保留输出目录排查。可用 `bash perf.sh 512 750` 只复测指定尺寸的全部配置。

新版 perf CSV 的 `l1_loads` 和 `l1_misses` 分别对应 r81d0 和 r08d1（退休的 load 微操作和发生 L1 miss 的退休 load 微操作），`miss_rate` 为二者之比（misses / loads）。`l1_replacements` 对应 r0151。三个事件只计用户态，覆盖整个程序，包括初始化。`*_per_iter` 均除以 n³。旧版 CSV 中的通用事件 L1-dcache-load-misses 在 Broadwell 上通常对应 L1D.REPLACEMENT。新旧同名列含义不同，勿直接拼接。核对结果后再更新绘图输入。

单独运行某个实现时，也可以手动用：

```bash
MM_ONLY=ikj ./mm 1 512             # 只跑 ikj
MM_ONLY=tiled_ijk:32 ./mm 1 512    # 只跑 T=32 的 tiled
```

### 4.4 画图（建议在本地）

服务器上一般没有 matplotlib，可以把 CSV 拷回本地再画：

```bash
# 在本地执行
# 方式 A clone 的路径：
scp "netid@ssh.clear.rice.edu:~/COMP_sys/proj_2/*.csv" .
# 方式 B scp 的路径：
# scp "netid@ssh.clear.rice.edu:~/proj_2/*.csv" .
pip3 install matplotlib        # 如果还没装
python3 plot.py <主机名>        # 例如 python3 plot.py pyrite，图输出到 figs/
```

### 4.5 注意事项

- 共享服务器上别人的程序会影响计时，尽量在负载低的时候跑。如果结果波动大，可以把重复次数加到 7 次或更多（`./run.sh 7`）。
- 我们组用于报告的数据要在**同一台机器**上跑出来，不要把不同机器的结果放在一起比较。
- `rand()` 在不同系统上生成的数可能不一样，但同一台机器上所有实现的输入相同，比较是公平的。

---

## 5. 结果

（待补充：跑完实验后在这里放图和主要发现。）

---

## 参考资料

- COMP/ELEC 425/554 讲义：*Tiling Matrix Multiply*, Fall 2025
- R. E. Bryant and D. R. O'Hallaron, *Computer Systems: A Programmer's Perspective*（讲义 Core i7 图的来源）
- M. S. Lam, E. E. Rothberg, and M. E. Wolf, "The cache performance and optimizations of blocked algorithms," ASPLOS 1991.
- K. Goto and R. A. van de Geijn, "Anatomy of high-performance matrix multiplication," ACM TOMS, 2008.
