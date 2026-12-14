# AI 辅助开发的求解器，107.13 秒解出 FHCP 全部 1,001 张图

测试平台为 Intel Core i7-8750H 和单张 GTX 1060。C++ / CUDA 版覆盖率为 **100%**。单图求解时间中位数为 **23.078 毫秒**，最慢一张用时 **3.411 秒**。[1,001 个哈密顿环](../results/native-auto.jsonl.xz)全部通过独立验证。

汇总仓库收录的 C++ 和 Python 求解日志，两个版本在 715 张图上共找到 **[5,895 个不同于官方参考解的哈密顿环](../results/comparison.csv)**。其中 170 个来自 [StructHCP 论文表 5](https://arxiv.org/pdf/2610.14780#page=8) 中三种配置均未解出的 17 张图。

[English](../README.md) · [运行求解器](#运行求解器) · [逐图结果](../results) · [复核结果](#复核结果) · [算法说明](method.md)

## 覆盖率与速度

| 求解器或参赛成绩 | 解出 / 1,001 | 覆盖率 | 10 秒内解出 | 单图用时中位数 |
|:--|--:|--:|--:|--:|
| **[FHCP-1001 · C++ / CUDA](../results/native-auto.csv)** | **1,001** | **100%** | **1,001** | **23.078 毫秒** |
| [FHCP-1001 · Python / Numba CUDA](../results/python-gh.csv) | 1,001 | 100% | 964 | 269.199 毫秒 |
| [2016 年竞赛冠军 Cohen 与 Coudert](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) | 985 | 98.4% | — | — |
| [下列三种配置合并去重](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | — | — |
| HCup · outside-mergecutset | 937 | 93.6% | — | — |
| Cut-set CEGAR · all | 937 | 93.6% | 563 | 4.24 秒 |
| StructHCP | 826 | 82.5% | 617 | 2.69 秒 |

最后三行来自 [StructHCP 论文表 1](https://arxiv.org/pdf/2610.14780#page=6)，沿用论文的测试环境、时限和计时口径。中位数按各方法成功求解的图计算，横线表示该项未报告。

在测速版本 [18622fa](https://github.com/ShuraArmor/FHCP-1001/tree/18622fa40a912987156b7257b1c4e40617dd8e35) 上，C++ 进程从启动到退出共用时 [107.130 秒](../results/native-auto.json)，包含 CUDA 初始化和结果输出。逐图求解时间合计 104.031 秒。[Python 原序测试](../results/python-gh.json)由五个进程共用一张显卡，整轮耗时 370.10 秒。[计时方法与历史版本](results.md#timing)

## 17 张难图的求解表现

C++ 版解出 **全部 17 张图**，单图用时中位数为 **1.054 秒**，最慢一张用时 **3.156 秒**。Python 版也解出全部 17 张图，单图中位数为 **11.291 秒**。两版都在[这组难图](../archive/evidence/StructHCP-table5-17.csv)中的 8 张上使用了自动周期搜索。每张图的存档中至少有两个不同于官方参考解的环。

## 多轮求解与去重统计

[官方答案包](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)为每张图提供一个参考环。[比对脚本](../tools/compare.py)逐图排除参考环，再按无向边集去重。同一个环换起点或反向遍历只计一次。[统计规则](results.md#counting-alternatives)

| 统计范围 | 找到其他解的图数 | 去重后的额外环数 | 其中来自 17 张难图 |
|:--|--:|--:|--:|
| C++ 测速当轮 | 675 | 675 | 16 |
| Python 测速当轮 | 682 | 682 | 17 |
| 以上两轮合并 | 703 | 1,323 | 31 |
| **全部存档合并** | **715** | **5,895** | **170** |

## 复核结果

从 [FHCP 官网](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)下载图和参考答案，分别解压到两个目录。以下命令使用 Python 3.12 标准库。前两条验证两轮测速的结果，第三条验证旧版 Python 的全集重排记录，最后一条读取参考答案并核对去重统计。

~~~powershell
python tools/verify_python.py D:\FHCP results/native-auto.jsonl.xz --fhcp --check-archive
python tools/verify_python.py D:\FHCP results/python-gh.jsonl.xz
python tools/verify_python.py D:\FHCP results/frontier-shuffled.jsonl.xz
python tools/compare.py D:\FHCP D:\solutions
~~~

## 运行求解器

在仓库根目录使用 Python 3.12 运行下列命令。将 `D:\FHCP` 换成存放 `graph1.hcp` 至 `graph1001.hcp` 的目录，每次使用新的输出文件名。想先试跑三张图，可以在任一求解命令末尾加上 `--ids 1 788 960`。

**[C++ / CUDA 版](../cpp/README.md)** 的测试环境为 Windows、MinGW-w64 和 CUDA 11.8。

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

[C++](../cpp/src/orbit.hpp) 和 [Python](../fhcp/solver.py) 都先根据顶点的度数推导必选边和必删边。当剩余图的边界较窄时，求解器可以在 GPU 上并行跟踪穿过边界的候选路径。如果切断两条边就能把图分开，求解器还可以分块求解，再把路径接回一个环。

遇到重复区域时，[C++](../cpp/src/periods.hpp) 和 [Python](../fhcp/periods.py) 会在最多 300 个区域构成的网络上搜索 1 到 16 的周期。两版在相同的 18 张图上得到了同一组结果。主路径上的每个小环都恰好走 10 步闭合。沿互补路径走 14 步，所有起点都会回到原位，部分小环可能更早闭合。[算法说明](method.md) · [周期发现与验证](reproduction.md#automatic-period-discovery)

## 运行测试

安装 Python 依赖后，在仓库根目录运行[测试套件](../tests)。测试使用合成图和仓库内的结果文件。安装了支持 OpenMP 的 g++ 后，还会用穷举结果核对 C++ 的周期搜索。

~~~powershell
python -m unittest discover -s tests
~~~

[C++ 源码索引](../cpp/README.md#source-map) · [Python 源码](../fhcp) · [验证脚本](../tools) · [早期实验](../archive)
