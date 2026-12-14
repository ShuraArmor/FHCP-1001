# Built with AI · All 1,001 FHCP graphs solved in 107.13 seconds

The C++ / CUDA solver achieved **100% coverage** on a GTX 1060 and an i7-8750H. The median solve took **23.078 ms** and the slowest took **3.411 s**. All [1,001 Hamiltonian cycles](results/native-auto.jsonl.xz) passed independent verification.

Across the C++ and Python logs in this repository, the solvers found **[5,895 distinct alternatives to the official tours](results/comparison.csv)** on 715 graphs, including 170 on the 17 graphs left unsolved by all three configurations in [StructHCP, Table 5](https://arxiv.org/pdf/2610.14780#page=8).

[中文](docs/zh.md) · [Run the solvers](#run-the-solvers) · [Per-graph results](results) · [Check the results](#check-the-results) · [How it works](docs/method.md)

## Speed and coverage

| Solver or submission | Solved / 1,001 | Coverage | Within 10 s | Median solve |
|:--|--:|--:|--:|--:|
| **[FHCP-1001 · C++ / CUDA](results/native-auto.csv)** | **1,001** | **100%** | **1,001** | **23.078 ms** |
| [FHCP-1001 · Python / Numba CUDA](results/python-gh.csv) | 1,001 | 100% | 964 | 269.199 ms |
| [2016 competition winners · Cohen & Coudert](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) | 985 | 98.4% | — | — |
| [Union of the three configurations below](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | — | — |
| HCup · outside-mergecutset | 937 | 93.6% | — | — |
| Cut-set CEGAR · all | 937 | 93.6% | 563 | 4.24 s |
| StructHCP | 826 | 82.5% | 617 | 2.69 s |

The last three rows use the hardware, budgets and timing protocols reported in [StructHCP, Table 1](https://arxiv.org/pdf/2610.14780#page=6). Medians cover successful solves. A dash indicates an unreported metric.

At benchmark revision [18622fa](https://github.com/ShuraArmor/FHCP-1001/tree/18622fa40a912987156b7257b1c4e40617dd8e35), the C++ process ran for [107.130 s](results/native-auto.json) from launch to exit, including CUDA initialization and output. Individual solves totaled 104.031 s. Five Python workers sharing one GPU completed the [original run](results/python-gh.json) in 370.10 s. [Timing protocol and earlier builds](docs/results.md#timing)

## Performance on the 17 hard instances

C++ solved **17/17** with a median of **1.054 s** and a maximum of **3.156 s**. Python solved all 17 with a median of **11.291 s**. Both solvers used automatic period discovery on 8 of the [17 graphs](archive/evidence/StructHCP-table5-17.csv). The archive contains at least two verified alternatives for each of the 17.

## Distinct Hamiltonian cycles

The [official archive](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) supplies one reference tour per graph. The [comparison script](tools/compare.py) excludes that tour and counts each remaining undirected edge set once per graph, regardless of starting vertex or direction. [Counting rules](docs/results.md#counting-alternatives)

| Runs included | Graphs with an alternative | Distinct alternatives | On the 17 |
|:--|--:|--:|--:|
| C++ benchmark run | 675 | 675 | 16 |
| Python benchmark run | 682 | 682 | 17 |
| Both runs combined | 703 | 1,323 | 31 |
| **All archived runs combined** | **715** | **5,895** | **170** |

## Check the results

Download the [FHCP graphs and solutions](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) into separate directories. The first two commands check the two benchmark runs. The third checks the previous shuffled Python run. Only the last command needs the official tours. These checks use Python 3.12 and the standard library.

~~~sh
python tools/verify_python.py /path/to/FHCP results/native-auto.jsonl.xz --fhcp --check-archive
python tools/verify_python.py /path/to/FHCP results/python-gh.jsonl.xz
python tools/verify_python.py /path/to/FHCP results/frontier-shuffled.jsonl.xz
python tools/compare.py /path/to/FHCP /path/to/solutions
~~~

## Run the solvers

Run from the repository root with Python 3.12. Point the commands at the folder containing `graph1.hcp` through `graph1001.hcp`. Use a new output filename for each run. To try three graphs first, add `--ids 1 788 960` to either solver command.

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

The [C++](cpp/src/orbit.hpp) and [Python](fhcp/solver.py) solvers first propagate forced edges. When the remaining graph has a narrow boundary, they can track partial paths across it on the GPU. Two-edge cuts allow the solver to work on smaller pieces and join the paths back into one cycle.

For repeated regions, [C++](cpp/src/periods.hpp) and [Python](fhcp/periods.py) search periods from 1 to 16 on networks of up to 300 regions. Both found the same pair on the same 18 graphs. Each primary orbit closes after 10 steps. All complementary orbits return to their starting points after 14 steps, though some may return earlier. [How the search works](docs/method.md) · [How to reproduce it](docs/reproduction.md#automatic-period-discovery)

## Tests

After installing the Python dependencies, run the [test suite](tests) from the repository root. It uses synthetic graphs and the bundled results. With g++ and OpenMP, it also compares the native period search against exhaustive enumeration.

~~~sh
python -m unittest discover -s tests
~~~

[C++ source map](cpp/README.md#source-map) · [Python source](fhcp) · [Verification tools](tools) · [Earlier experiments](archive)
