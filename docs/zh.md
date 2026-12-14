# 97.41 秒，解出 FHCP 全部 1,001 张图

**一张 GTX 1060，搭配 i7-8750H，覆盖率 100%。** C++ 版单图求解时间中位数为 **20.193 毫秒**，最慢一张用了 **3.212 秒**。[1,001 个哈密顿环](../results/native.jsonl.xz)全部通过独立验证。

把 Python 和 C++ 历次存档合在一起，我们在 715 张图上找到了 **[5,033 个不同于官方参考解的环](../results/comparison.csv)**。其中 150 个来自 [StructHCP 论文表 5](https://arxiv.org/pdf/2610.14780#page=8) 中三种配置都没解出的那 17 张图。

[English](../README.md) · [C++ / CUDA 源码](../cpp) · [Python 源码](../fhcp) · [复核结果](#复核结果) · [算法说明](method.md)

## 覆盖率与速度

| 求解器或参赛成绩 | 解出 / 1,001 | 覆盖率 | 10 秒内解出 | 单图用时中位数 |
|:--|--:|--:|--:|--:|
| **[FHCP-1001 · C++ / CUDA](../results/native.csv)** | **1,001** | **100%** | **1,001** | **20.193 毫秒** |
| [FHCP-1001 · Python / Numba CUDA](../results/frontier-original.csv) | 1,001 | 100% | 965 | 290.034 毫秒 |
| [2016 年竞赛冠军 Cohen 与 Coudert](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) | 985 | 98.4% | — | — |
| [下列三种配置合并去重](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | — | — |
| HCup · outside-mergecutset | 937 | 93.6% | — | — |
| Cut-set CEGAR · all | 937 | 93.6% | 563 | 4.24 秒 |
| StructHCP | 826 | 82.5% | 617 | 2.69 秒 |

最后三行来自 [StructHCP 论文表 1](https://arxiv.org/pdf/2610.14780#page=6)。中位数只统计各方法解出的图。各项研究的硬件、时限和计时范围不同，无法据此推算同等条件下的加速倍数。横线表示缺少可比数据。

[97.410 秒](../results/native.json)是 C++ 进程从启动到退出的用时，包含 CUDA 初始化和结果输出。输入打包在启动前完成，独立验环在退出后进行。逐图求解时间合计 94.846 秒。[Python 原序测试](../results/frontier-original.json)由五个进程共用一张显卡，整轮耗时 314.77 秒。[计时口径与历史成绩](results.md)

## 三种配置都没解出的 17 张图

C++ 版 **17 张全部通过**，单图中位数 **1.015 秒**，最慢 **2.573 秒**。Python 版在原序和打乱后规范化的两轮测试中也都解出了这 17 张图。合并全部存档后，每张至少有两个不同于官方参考解的环。

| 统计范围 | 找到其他解的图数 | 去重后的额外环数 | 其中来自 17 张难图 |
|:--|--:|--:|--:|
| 当前 C++ 版单次运行 | 673 | 673 | 16 |
| 当前 Python 版原序与重排两轮 | 699 | 1,318 | 32 |
| 以上三轮合并 | 709 | 1,945 | 46 |
| **再合并历次存档** | **715** | **5,033** | **150** |

[官方答案包](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)每张图给出一个参考环。我们按原图的边集去重，换起点、反向走都算同一个环。5,033 是多轮实验的累计数，不能据此判断谁最先找到这些环，也不能推断每张图共有多少解。[统计规则与明细](results.md#counting-alternatives)

## 复核结果

先从 [FHCP 官网](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/)分别下载图和参考答案，解压到两个目录。以下命令只需要 Python 3.12 标准库。只有最后一条需要参考答案。

~~~powershell
python tools/verify_python.py D:\FHCP results/native.jsonl.xz --fhcp --check-archive
python tools/verify_python.py D:\FHCP results/frontier-original.jsonl.xz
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

用 GPU 时，改装 `requirements-cuda.txt` 并指定 `--device cuda`。复现表中的 Python 测速请使用[五进程测试脚本](reproduction.md#five-process-replay)。

两个版本都在 FHCP 上开发和调试。C++ 版的周期分支使用固定的 10 和 14，Python 版会[从图中自动发现周期](reproduction.md#automatic-period-discovery)。

## 缘起

我最初只想知道，能不能让图里不同位置的局部选择相互影响，最后自己形成一个大环。我和 Codex 一起试了很多种规则。现在的程序会同时保留穿过一个区域的几种走法，检查它们拼起来是否连通，再调整那些让小环彼此孤立的选择。它也会用到显式搜索和回溯。

[算法说明](method.md) · [测试](../tests) · [早期实验](../archive)
