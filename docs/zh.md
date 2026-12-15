# AI 辅助开发的求解器，连续五轮解出 FHCP 全部 1,001 张图

据我们所知，**FHCP-1001 是首个在一次运行中解出 FHCP 全部 1,001 张图的求解器**。求解时只需输入图，无需官方参考解。[与此前公开成绩的对比](#覆盖率与速度)

同一个 C++ / CUDA 程序在 Intel Core i7-8750H 和单张 GTX 1060 上连续五轮解出全套题，**每轮 1,001/1,001**。求解进程整轮用时中位数为 **123.99 秒**。返回的 [5,005 个环](../results/repeats.tar.xz)全部通过[独立验证](#复核结果)。

汇总用于解集比对的 18 份 C++ 和 Python 日志，两个版本在 715 张图上共找到 **[5,895 个不同于官方参考解的哈密顿环](../results/comparison.csv)**。其中 170 个来自 [StructHCP 论文表 5](https://arxiv.org/pdf/2610.14780#page=8) 中三种配置均未解出的 17 张图。

[English](../README.md) · [运行求解器](#运行求解器) · [逐图结果](../results) · [复核结果](#复核结果) · [算法说明](method.md)

## 五轮复测

[同一版本](https://github.com/ShuraArmor/FHCP-1001/tree/e924f234136b37c1a8f1a9f7263ffa155dfa599d)、相同的原始图序，每轮启动一个新进程。整轮计时包含 CUDA 初始化、读入打包数据和写出结果，打包和独立验环在计时外完成。每张图的耗时包含内部重试。共 **5,004/5,005** 次求解在 10 秒内完成。

| 轮次 | 验证通过 | 整轮用时 | 单图中位数 | 单图最长用时 | 额外尝试次数 |
|:--|--:|--:|--:|--:|--:|
| 1 | 1,001 | 139.32 秒 | 23.953 毫秒 | 13.836 秒 (#919) | 2 |
| 2 | 1,001 | 139.00 秒 | 30.744 毫秒 | 3.501 秒 (#931) | 0 |
| 3 | 1,001 | 121.17 秒 | 25.662 毫秒 | 3.848 秒 (#981) | 0 |
| 4 | 1,001 | 105.27 秒 | 21.293 毫秒 | 3.709 秒 (#931) | 0 |
| 5 | 1,001 | 123.99 秒 | 25.140 毫秒 | 4.211 秒 (#981) | 0 |

另选 15 张图做了 8 轮压力测试，**120/120** 次通过。此前出现超时的图 888 和 904 也在其中。[逐轮数据](../results/repeats.csv) · [复测方法与记录](results.md#repeatability)

## 覆盖率与速度

截至 **2026 年 12 月 15 日**，我们检索了已发表论文、预印本和公开代码仓库，未找到更早的单次运行解出全套题的公开记录。[2016 年官方竞赛冠军](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)提交了 **985** 张图的解。2026 年 10 月，[StructHCP 预印本表 2](https://arxiv.org/pdf/2610.14780#page=6) 将该方法与此前精确算法公开的逐图结果合并去重，共覆盖 **984** 张图。

| 求解器或参赛成绩 | 解出 / 1,001 | 覆盖率 | 10 秒内解出 | 单图用时中位数 |
|:--|--:|--:|--:|--:|
| **[C++ / CUDA · e924f23 · 五轮范围](../results/repeats.csv)** | **1,001** | **100%** | **1,000–1,001** | **21.293–30.744 毫秒** |
| [FHCP-1001 · C++ / CUDA · 18622fa](../results/native-auto.csv) | 1,001 | 100% | 1,001 | 23.078 毫秒 |
| [FHCP-1001 · Python / Numba CUDA · 18622fa](../results/python-gh.csv) | 1,001 | 100% | 964 | 269.199 毫秒 |
| [2016 年竞赛冠军 Cohen 与 Coudert](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) | 985 | 98.4% | — | — |
| [下列三种配置合并去重](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | — | — |
| HCup · outside-mergecutset | 937 | 93.6% | — | — |
| Cut-set CEGAR · all | 937 | 93.6% | 563 | 4.24 秒 |
| StructHCP | 826 | 82.5% | 617 | 2.69 秒 |

首行给出五轮中每轮的 10 秒内完成数和单图中位数的范围。接下来两行是早期版本各一次完整测速。最后三行来自 [StructHCP 论文表 1](https://arxiv.org/pdf/2610.14780#page=6)，沿用论文的测试环境、时限和计时口径。中位数按各方法成功求解的图计算，横线表示该项未报告。

在测速版本 [18622fa](https://github.com/ShuraArmor/FHCP-1001/tree/18622fa40a912987156b7257b1c4e40617dd8e35) 上，C++ 进程从启动到退出共用时 [107.130 秒](../results/native-auto.json)，包含 CUDA 初始化和结果输出。逐图求解时间合计 104.031 秒。[Python 原序测试](../results/python-gh.json)由五个进程共用一张显卡，整轮耗时 370.10 秒。[计时方法与历史版本](results.md#timing)

## 17 张难图的求解表现

基准版本 18622fa 的 C++ 求解器解出 **全部 17 张图**，单图用时中位数为 **1.054 秒**，最慢一张用时 **3.156 秒**。Python 版也解出全部 17 张图，单图中位数为 **11.291 秒**。两版都在[这组难图](../archive/evidence/StructHCP-table5-17.csv)中的 8 张上使用了自动周期搜索。每张图的存档中至少有两个不同于官方参考解的环。

## 多轮求解与去重统计

[官方答案包](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)为每张图提供一个参考环。[比对脚本](../tools/compare.py)逐图排除参考环，再按无向边集去重。同一个环换起点或反向遍历只计一次。[统计规则](results.md#counting-alternatives)

| 统计范围 | 找到其他解的图数 | 去重后的额外环数 | 其中来自 17 张难图 |
|:--|--:|--:|--:|
| C++ 测速当轮 | 675 | 675 | 16 |
| Python 测速当轮 | 682 | 682 | 17 |
| 以上两轮合并 | 703 | 1,323 | 31 |
| **18 份比对日志合并** | **715** | **5,895** | **170** |

## 复核结果

从 [FHCP 官网](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)下载题集，解压后将 `D:\FHCP` 换成直接存放 `graph1.hcp` 至 `graph1001.hcp` 的目录。以下命令在仓库根目录运行，只需 Python 3.12 标准库。 [下载文件的 SHA-256](results.md#reproducing-the-numbers)

~~~powershell
python tools/verify_repeats.py D:\FHCP
~~~

这条命令核对文件哈希，逐条检查五轮全量和八轮压力测试中的环，并从日志重算[逐轮统计](../results/repeats.csv)。预期输出为全量 5,005 个环、压力测试 120 个环，五轮进程用时中位数 123.99 秒。[重新跑五轮](results.md#repeat-the-solves)会产生新的环和计时记录，具体路径和耗时可能变化。

以下前三条命令验证早期的两次测速和一次重排测试。最后一条重算 18 份日志的去重统计，需要把官网的参考解另行解压到直接包含 `graph1.hcp.tou` 等文件的目录。

~~~powershell
python tools/verify_python.py D:\FHCP results/native-auto.jsonl.xz --fhcp --check-archive
python tools/verify_python.py D:\FHCP results/python-gh.jsonl.xz
python tools/verify_python.py D:\FHCP results/frontier-shuffled.jsonl.xz
python tools/compare.py D:\FHCP D:\solutions
~~~

## 运行求解器

在仓库根目录使用 Python 3.12 运行下列命令。将 `D:\FHCP` 换成存放 `graph1.hcp` 至 `graph1001.hcp` 的目录，每次使用新的输出文件名。想先试跑三张图，可以在任一求解命令末尾加上 `--ids 1 788 960`。

**[C++ / CUDA 版](../cpp/README.md)** 使用 Windows、MinGW-w64 g++ 13.2 和 CUDA 11.8。成功时应看到 `1001/1001 verified`。搜索有时间限制，若出现 `unknown`，该轮应按实际通过数计。

~~~powershell
.\cpp\build.ps1
python cpp/run.py D:\FHCP --out out/native.jsonl
~~~

**[Python 版](reproduction.md)** 可以直接用 CPU 运行。

~~~powershell
python -m pip install -r requirements.txt
python -m fhcp D:\FHCP --device cpu --out run.jsonl
~~~

使用 GPU 时，安装 `requirements-cuda.txt` 中的依赖并指定 `--device cuda`。复现表中的 Python 测速请使用[五进程测试脚本](reproduction.md#five-process-replay)。

## 算法概览

当短环候选较密集时，新版让五个线程在预定的冲突次数交换约束，再各自继续搜索。在分区求解时，每个区域至少要有两条边通向外部，求解器会提前排除无法满足这个条件的局部路径。[实现细节](../cpp/README.md#search-stability)

[C++](../cpp/src/orbit.hpp) 和 [Python](../fhcp/solver.py) 都先根据顶点的度数推导必选边和必删边。当剩余图的边界较窄时，求解器可以在 GPU 上并行跟踪穿过边界的候选路径。如果切断两条边就能把图分开，求解器还可以分块求解，再把路径接回一个环。

遇到重复区域时，[C++](../cpp/src/periods.hpp) 和 [Python](../fhcp/periods.py) 会在最多 300 个区域构成的网络上搜索 1 到 16 的周期。两版在相同的 18 张图上得到了同一组结果。主路径上的每个小环都恰好走 10 步闭合。沿互补路径走 14 步，所有起点都会回到原位，部分小环可能更早闭合。[算法说明](method.md) · [周期发现与验证](reproduction.md#automatic-period-discovery)

## 运行测试

安装 Python 依赖后，在仓库根目录运行[测试套件](../tests)。测试使用合成图和仓库内的结果文件。安装了支持 OpenMP 的 g++ 后，还会用穷举结果核对 C++ 的周期搜索。

~~~powershell
python -m unittest discover -s tests
~~~

[C++ 源码索引](../cpp/README.md#source-map) · [Python 源码](../fhcp) · [验证脚本](../tools) · [早期实验](../archive)
