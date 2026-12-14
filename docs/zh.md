# AI 辅助开发的求解器，107.13 秒解出 FHCP 全部 1,001 张图

测试平台为 Intel Core i7-8750H 和单张 GTX 1060。C++ / CUDA 版覆盖率为 **100%**。单图求解时间中位数为 **23.078 毫秒**，最慢一张用时 **3.411 秒**。[1,001 个哈密顿环](../results/native-auto.jsonl.xz)全部通过独立验证。

汇总仓库收录的 C++ 和 Python 求解日志，两个版本在 715 张图上共找到 **[5,895 个不同于官方参考解的哈密顿环](../results/comparison.csv)**。其中 170 个来自 [StructHCP 论文表 5](https://arxiv.org/pdf/2610.14780#page=8) 中三种配置均未解出的 17 张图。

[English](../README.md) · [C++ / CUDA 源码](../cpp) · [Python 源码](../fhcp) · [复核结果](#复核结果) · [算法说明](method.md)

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

C++ 进程从启动到退出共用时 [107.130 秒](../results/native-auto.json)，包含 CUDA 初始化和结果输出。逐图求解时间合计 104.031 秒。固定周期旧版的进程用时为 [97.41 秒](../results/native.json)。[Python 原序测试](../results/python-gh.json)由五个进程共用一张显卡，整轮耗时 370.10 秒。[计时方法](results.md#timing)

## 17 张难图的求解表现

C++ 版解出 **全部 17 张图**，单图用时中位数为 **1.054 秒**，最慢一张用时 **3.156 秒**。Python 版也解出全部 17 张图，单图中位数为 **11.291 秒**。每张图的存档中至少有两个不同于官方参考解的环。

## 多轮求解与去重统计

[官方答案包](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)为每张图提供一个参考环。[比对脚本](../tools/compare.py)逐图排除参考环，再按无向边集去重。同一个环换起点或反向遍历只计一次。[统计规则](results.md#counting-alternatives)

| 统计范围 | 找到其他解的图数 | 去重后的额外环数 | 其中来自 17 张难图 |
|:--|--:|--:|--:|
| 当前 C++ 版单次运行 | 675 | 675 | 16 |
| 当前 Python 版单次运行 | 682 | 682 | 17 |
| 以上两轮合并 | 703 | 1,323 | 31 |
| **全部存档合并** | **715** | **5,895** | **170** |

## 复核结果

从 [FHCP 官网](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)下载图和参考答案，分别解压到两个目录。以下命令使用 Python 3.12 标准库。前两条验证当前版本的结果，第三条验证旧版 Python 的全集重排记录，最后一条读取参考答案并核对去重统计。

~~~powershell
python tools/verify_python.py D:\FHCP results/native-auto.jsonl.xz --fhcp --check-archive
python tools/verify_python.py D:\FHCP results/python-gh.jsonl.xz
python tools/verify_python.py D:\FHCP results/frontier-shuffled.jsonl.xz
python tools/compare.py D:\FHCP D:\solutions
~~~

## 运行求解器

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

求解器根据图结构选择搜索方法。对于包含重复区域的图，程序先枚举各区域内部的可行路径，再通过连通性约束把它们接成一个环。

[C++](../cpp/src/periods.hpp) 和 [Python](../fhcp/periods.py) 都从图中自动发现周期。两个版本分别在 1 到 16 的范围内搜索，在相同的 18 张图上得到主周期 10 和互补路径的共同返回时间 14。[周期发现与验证](reproduction.md#automatic-period-discovery)

[算法说明](method.md) · [测试](../tests) · [早期实验](../archive)
