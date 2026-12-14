# All 1,001 FHCP graphs solved in 97.41 seconds

**100% coverage on a single GTX 1060 and an i7-8750H.** The median C++ solve took **20.193 ms**. The slowest took **3.212 s**. We independently verified [all 1,001 Hamiltonian cycles](results/native.jsonl.xz).

Across our saved C++ and Python runs, we found **[5,033 distinct cycles beyond the official examples](results/comparison.csv)** on 715 graphs. That includes 150 alternatives on the 17 graphs missed by all three configurations in [StructHCP, Table 5](https://arxiv.org/pdf/2610.14780#page=8).

[中文](docs/zh.md) · [C++ / CUDA](cpp) · [Python](fhcp) · [Check the results](#check-the-results) · [How it works](docs/method.md)

## Speed and coverage

| Solver or submission | Solved / 1,001 | Coverage | Within 10 s | Median solve |
|:--|--:|--:|--:|--:|
| **[FHCP-1001 · C++ / CUDA](results/native.csv)** | **1,001** | **100%** | **1,001** | **20.193 ms** |
| [FHCP-1001 · Python / Numba CUDA](results/frontier-original.csv) | 1,001 | 100% | 965 | 290.034 ms |
| [2016 competition winners · Cohen & Coudert](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) | 985 | 98.4% | — | — |
| [Union of the three configurations below](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | — | — |
| HCup · outside-mergecutset | 937 | 93.6% | — | — |
| Cut-set CEGAR · all | 937 | 93.6% | 563 | 4.24 s |
| StructHCP | 826 | 82.5% | 617 | 2.69 s |

[StructHCP, Table 1](https://arxiv.org/pdf/2610.14780#page=6) reports the last three rows. Medians cover successful solves. Hardware, budgets and timing boundaries differ across studies. A dash means no comparable figure was reported.

The [97.410 s](results/native.json) measures one native process, including CUDA startup and tour output. Packing inputs and independently verifying the output happen outside that interval. Individual solves sum to 94.846 s. The [Python run](results/frontier-original.json) took 314.77 s with five workers sharing one GPU. [Timing details and historical runs](docs/results.md)

## The 17 graphs all three missed

C++ solved **17/17** with a median of **1.015 s** and a maximum of **2.573 s**. Python also solved all 17, both in the original order and after shuffling and canonicalization. Across the archive, every one of the 17 has at least two verified alternatives to the official tour.

| Runs included | Graphs with an alternative | Distinct alternatives | On the 17 |
|:--|--:|--:|--:|
| Current C++ run alone | 673 | 673 | 16 |
| Current Python runs, original and shuffled | 699 | 1,318 | 32 |
| All three current runs | 709 | 1,945 | 46 |
| **Current and historical runs combined** | **715** | **5,033** | **150** |

We compare each tour with the [official example for that graph](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). Changing the starting vertex or direction counts once. The total spans multiple runs and versions. It does not establish who first found a cycle or how many other solutions exist. [Counting rules and per-graph data](docs/results.md#counting-alternatives)

## Check the results

Download the [FHCP graphs and solutions](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) into separate directories. Only the last command needs the official tours. These checks use Python 3.12 and the standard library.

~~~sh
python tools/verify_python.py /path/to/FHCP results/native.jsonl.xz --fhcp --check-archive
python tools/verify_python.py /path/to/FHCP results/frontier-original.jsonl.xz
python tools/verify_python.py /path/to/FHCP results/frontier-shuffled.jsonl.xz
python tools/compare.py /path/to/FHCP /path/to/solutions
~~~

## Run the solvers

**[C++ / CUDA](cpp/README.md)** on Windows with MinGW-w64 and CUDA 11.8

~~~powershell
.\cpp\build.ps1
python cpp/run.py D:\FHCP --out out/native.jsonl
~~~

**[Python](docs/reproduction.md)** on CPU

~~~sh
python -m pip install -r requirements.txt
python -m fhcp /path/to/FHCP --device cpu --out run.jsonl
~~~

For CUDA use `requirements-cuda.txt` and `--device cuda`. The [five-worker benchmark](docs/reproduction.md#five-process-replay) reproduces the Python timing protocol.

The C++ periodic search tests lengths 10 and 14. [Python discovers the periods](docs/reproduction.md#automatic-period-discovery) from the graph. We developed both solvers on FHCP.

## Why I started

I wanted to know whether one cycle could emerge from local choices interacting across a graph. I worked with Codex to test that idea. The solver keeps several ways through a region, checks how they connect and revises choices that leave separate loops. It also uses explicit search and backtracking. [Algorithm](docs/method.md) · [Tests](tests) · [Earlier experiments](archive)
