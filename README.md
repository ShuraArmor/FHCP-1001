# Built with AI · All 1,001 FHCP graphs solved in 97.41 seconds

The C++ / CUDA solver achieved **100% coverage** on a GTX 1060 and an i7-8750H. The median solve took **20.193 ms** and the slowest took **3.212 s**. All [1,001 Hamiltonian cycles](results/native.jsonl.xz) passed independent verification.

Across all recorded C++ and Python runs, the solvers found **[5,033 distinct alternatives to the official tours](results/comparison.csv)** on 715 graphs, including 150 on the 17 graphs left unsolved by all three configurations in [StructHCP, Table 5](https://arxiv.org/pdf/2610.14780#page=8).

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

The last three rows use the results and timing protocols reported in [StructHCP, Table 1](https://arxiv.org/pdf/2610.14780#page=6). Medians cover successful solves. A dash indicates an unreported metric.

The C++ process ran for [97.410 s](results/native.json) from launch to exit, including CUDA initialization and output. Individual solves totaled 94.846 s. Five Python workers sharing one GPU completed the [original run](results/frontier-original.json) in 314.77 s. [Timing protocol](docs/results.md#timing)

## Performance on the 17 hard instances

C++ solved **17/17** with a median of **1.015 s** and a maximum of **2.573 s**. Python solved all 17 in both the original and shuffled, canonicalized runs. The archive contains at least two verified alternatives for each of these graphs.

## Distinct Hamiltonian cycles

The [official archive](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) supplies one reference tour per graph. The [comparison script](tools/compare.py) excludes that tour and counts each remaining undirected edge set once per graph, regardless of starting vertex or direction. [Counting rules](docs/results.md#counting-alternatives)

| Runs included | Graphs with an alternative | Distinct alternatives | On the 17 |
|:--|--:|--:|--:|
| Current C++ run alone | 673 | 673 | 16 |
| Current Python runs, original and shuffled | 699 | 1,318 | 32 |
| All three current runs | 709 | 1,945 | 46 |
| **Current and historical runs combined** | **715** | **5,033** | **150** |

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

## Algorithm

The solver selects a search method from the graph structure. On graphs with repeated regions, it enumerates local paths and uses connectivity constraints to join them into one cycle. The C++ periodic search tests lengths 10 and 14. [Python derives the periods](docs/reproduction.md#automatic-period-discovery) from the graph.

[Algorithm details](docs/method.md) · [Tests](tests) · [Earlier experiments](archive)
