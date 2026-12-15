# Built with AI · All 1,001 FHCP graphs solved five times in a row

To the best of our knowledge, **FHCP-1001 is the first solver to solve all 1,001 FHCP instances in a single documented run**. It needs only the input graphs. [Comparison with earlier results](#speed-and-coverage)

The same C++ / CUDA executable solved **1,001/1,001 graphs five times in a row** on an i7-8750H and a single GTX 1060. Median wall time per native process was **123.99 seconds**. All [5,005 tours](results/repeats.tar.xz) passed [independent verification](#check-the-results).

Across the 18 C++ and Python logs used for the tour comparison, the solvers found **[5,895 distinct alternatives to the official tours](results/comparison.csv)** on 715 graphs, including 170 on the 17 graphs left unsolved by all three configurations in [StructHCP, Table 5](https://arxiv.org/pdf/2610.14780#page=8).

[中文](docs/zh.md) · [Run the solvers](#run-the-solvers) · [Per-graph results](results) · [Check the results](#check-the-results) · [How it works](docs/method.md)

## Five full runs

Each run started a new process from the same build ([e924f23](https://github.com/ShuraArmor/FHCP-1001/tree/e924f234136b37c1a8f1a9f7263ffa155dfa599d)) and used the original graph order. The clock includes CUDA initialization, reading packed input and writing raw tours. Packing and independent verification happen outside the timer. Per-graph times include internal retries. **5,004 of 5,005** solves finished within 10 seconds.

| Run | Verified | Wall time | Median solve | Slowest solve | Extra attempts |
|:--|--:|--:|--:|--:|--:|
| 1 | 1,001 | 139.32 s | 23.953 ms | 13.836 s (#919) | 2 |
| 2 | 1,001 | 139.00 s | 30.744 ms | 3.501 s (#931) | 0 |
| 3 | 1,001 | 121.17 s | 25.662 ms | 3.848 s (#981) | 0 |
| 4 | 1,001 | 105.27 s | 21.293 ms | 3.709 s (#931) | 0 |
| 5 | 1,001 | 123.99 s | 25.140 ms | 4.211 s (#981) | 0 |

Eight additional runs on 15 selected graphs verified **120/120** tours, including graphs 888 and 904, which had previously timed out. [Run data](results/repeats.csv) · [Replay and verification](docs/results.md#repeatability)

## Speed and coverage

Our search of published papers, preprints and public code repositories through **December 15, 2026** found no earlier report of a solver completing the full set in one run. The [2016 competition winners](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) submitted tours for **985** graphs. In October 2026, [StructHCP, Table 2](https://arxiv.org/pdf/2610.14780#page=6) reported **984** distinct graphs covered by combining its results with previously published per-instance results from exact methods.

| Solver or submission | Solved / 1,001 | Coverage | Within 10 s | Median solve |
|:--|--:|--:|--:|--:|
| **[C++ / CUDA · e924f23 · range over five runs](results/repeats.csv)** | **1,001** | **100%** | **1,000–1,001** | **21.293–30.744 ms** |
| [FHCP-1001 · C++ / CUDA · 18622fa](results/native-auto.csv) | 1,001 | 100% | 1,001 | 23.078 ms |
| [FHCP-1001 · Python / Numba CUDA · 18622fa](results/python-gh.csv) | 1,001 | 100% | 964 | 269.199 ms |
| [2016 competition winners · Cohen & Coudert](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) | 985 | 98.4% | — | — |
| [Union of the three configurations below](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | — | — |
| HCup · outside-mergecutset | 937 | 93.6% | — | — |
| Cut-set CEGAR · all | 937 | 93.6% | 563 | 4.24 s |
| StructHCP | 826 | 82.5% | 617 | 2.69 s |

The first row shows the range of per-run counts and medians. The next two rows each report one earlier benchmark run. The last three rows use the hardware, budgets and timing protocols reported in [StructHCP, Table 1](https://arxiv.org/pdf/2610.14780#page=6). Medians cover successful solves. A dash indicates an unreported metric.

At benchmark revision [18622fa](https://github.com/ShuraArmor/FHCP-1001/tree/18622fa40a912987156b7257b1c4e40617dd8e35), the C++ process ran for [107.130 s](results/native-auto.json) from launch to exit, including CUDA initialization and output. Individual solves totaled 104.031 s. Five Python workers sharing one GPU completed the [original run](results/python-gh.json) in 370.10 s. [Timing protocol and earlier builds](docs/results.md#timing)

## Performance on the 17 hard instances

The 18622fa C++ benchmark solved **17/17** with a median of **1.054 s** and a maximum of **3.156 s**. Python solved all 17 with a median of **11.291 s**. Both solvers used automatic period discovery on 8 of the [17 graphs](archive/evidence/StructHCP-table5-17.csv). The archive contains at least two verified alternatives for each of the 17.

## Distinct Hamiltonian cycles

The [official archive](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) supplies one reference tour per graph. The [comparison script](tools/compare.py) excludes that tour and counts each remaining undirected edge set once per graph, regardless of starting vertex or direction. [Counting rules](docs/results.md#counting-alternatives)

| Runs included | Graphs with an alternative | Distinct alternatives | On the 17 |
|:--|--:|--:|--:|
| C++ benchmark run | 675 | 675 | 16 |
| Python benchmark run | 682 | 682 | 17 |
| Both runs combined | 703 | 1,323 | 31 |
| **All 18 comparison logs** | **715** | **5,895** | **170** |

## Check the results

Download and extract the [FHCP Challenge Set](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). Point the command at the folder containing `graph1.hcp` through `graph1001.hcp`. Run from the repository root with Python 3.12. All checks use only the standard library. [Download checksums](docs/results.md#reproducing-the-numbers)

~~~sh
python tools/verify_repeats.py /path/to/FHCP
~~~

This checks file hashes, validates every cycle and recomputes the [run summaries](results/repeats.csv). Expect 5,005 full-set cycles, 120 stress-test cycles and a recorded median wall time of 123.99 s. [Running the solver five times](docs/results.md#repeat-the-solves) produces fresh logs. The tours and elapsed times can vary.

The first three commands below verify the two earlier benchmarks and the shuffled Python run. The last recomputes the 18-log comparison using the official solutions from the same website. Extract them separately and point it at the folder containing `graph1.hcp.tou` through `graph1001.hcp.tou`.

~~~sh
python tools/verify_python.py /path/to/FHCP results/native-auto.jsonl.xz --fhcp --check-archive
python tools/verify_python.py /path/to/FHCP results/python-gh.jsonl.xz
python tools/verify_python.py /path/to/FHCP results/frontier-shuffled.jsonl.xz
python tools/compare.py /path/to/FHCP /path/to/solutions
~~~

## Run the solvers

Run from the repository root with Python 3.12. Point the commands at the folder containing `graph1.hcp` through `graph1001.hcp`. Use a new output filename for each run. To try three graphs first, add `--ids 1 788 960` to either solver command.

**[C++ / CUDA](cpp/README.md)** on Windows with MinGW-w64 g++ 13.2 and CUDA 11.8. A successful full run prints `1001/1001 verified`. Search is time-limited. Count any `unknown` result as unsolved for that run.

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

When short subtours are dense, five workers exchange constraints at fixed conflict counts, then continue independently. In the district solver, each proper district needs at least two links to the rest of the graph. Enforcing this rule early eliminates many local choices before assembly. [Implementation notes](cpp/README.md#search-stability)

The [C++](cpp/src/orbit.hpp) and [Python](fhcp/solver.py) solvers first propagate forced edges. When the remaining graph has a narrow boundary, they can track partial paths across it on the GPU. Two-edge cuts allow the solver to work on smaller pieces and join the paths back into one cycle.

For repeated regions, [C++](cpp/src/periods.hpp) and [Python](fhcp/periods.py) search periods from 1 to 16 on networks of up to 300 regions. Both found the same pair on the same 18 graphs. Each primary orbit closes after 10 steps. All complementary orbits return to their starting points after 14 steps, though some may return earlier. [How the search works](docs/method.md) · [How to reproduce it](docs/reproduction.md#automatic-period-discovery)

## Tests

After installing the Python dependencies, run the [test suite](tests) from the repository root. It uses synthetic graphs and the bundled results. With g++ and OpenMP, it also compares the native period search against exhaustive enumeration.

~~~sh
python -m unittest discover -s tests
~~~

[C++ source map](cpp/README.md#source-map) · [Python source](fhcp) · [Verification tools](tools) · [Earlier experiments](archive)
