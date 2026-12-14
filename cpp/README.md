# C++ and CUDA solver

The [five full runs](../docs/results.md#repeatability) used [e924f23](https://github.com/ShuraArmor/FHCP-1001/tree/e924f234136b37c1a8f1a9f7263ffa155dfa599d). The [C++ benchmark](../results/native-auto.csv) at [18622fa](https://github.com/ShuraArmor/FHCP-1001/tree/18622fa40a912987156b7257b1c4e40617dd8e35) uses automatic period discovery. The [fixed-period version](https://github.com/ShuraArmor/FHCP-1001/tree/5ac4f4c2e0003838d0c77e91f0294d164da6f844/cpp) and [v1.0.0](https://github.com/ShuraArmor/FHCP-1001/tree/v1.0.0/src) have separate [timing records](../docs/results.md).

## Build and run

The recorded run used 64-bit Windows, MinGW-w64 g++ 13.2.0 with OpenMP, CUDA Toolkit 11.8, NVRTC and a GTX 1060 6 GB. Put g++, nvcc and the CUDA runtime DLLs on PATH. The kernels compile at startup for `compute_61` in [device.hpp](src/device.hpp). Other toolkits or devices may require a different target. The [Python solver](../docs/reproduction.md) also has a CPU path.

From the repository root, use PowerShell and the original FHCP directory containing graph1.hcp through graph1001.hcp.

~~~powershell
.\cpp\build.ps1
python cpp/run.py D:\FHCP --ids 1 788 960 --out out/sample.jsonl
python cpp/run.py D:\FHCP --out out/native.jsonl
python tools/verify_python.py D:\FHCP out/native.jsonl --fhcp --csv out/native.csv
~~~

Choose a fresh output stem each time. The runner writes tours to the requested .jsonl file and process wall time to a sibling .json file. [run.py](run.py) packs the graphs in a temporary directory, launches one process with passive OpenMP waiting, converts zero-based tours to one-based JSONL and checks the edges against the input. The native process reads a stream of graphs, with no filenames or official solutions. Keep the three .cuh files in src for runtime compilation. [device.hpp](src/device.hpp) loads [link.cuh](src/link.cuh) for the shared state encoding, then [region.cuh](src/region.cuh) and [retain.cuh](src/retain.cuh) for the two GPU kernels and path reconstruction.

## Source map

| Start here | Purpose |
|---|---|
| [complete.cpp](src/complete.cpp), [orbit.hpp](src/orbit.hpp) | Attempt budget, deterministic retries and selection of methods |
| [field.hpp](src/field.hpp), [cuts.hpp](src/cuts.hpp) | Forced edges and two-edge cuts |
| [device.hpp](src/device.hpp), [region.cuh](src/region.cuh) | GPU buffers, compilation and boundary transitions |
| [rooms.hpp](src/rooms.hpp), [transit.hpp](src/transit.hpp) | Local traversals and connections between regions |
| [periods.hpp](src/periods.hpp) | Discover compatible periods and verify their permutations |
| [courses.hpp](src/courses.hpp) | Join periodic paths and search partially broken covers |
| [pool.hpp](src/pool.hpp), [signals3.hpp](src/signals3.hpp) | Batched conflict exchange and path closure |
| [clauses.hpp](src/clauses.hpp), [waves.hpp](src/waves.hpp) | Watched literals and SAT propagation |
| [districts.hpp](src/districts.hpp) | Border constraints and reconstruction of connected district choices |

## Search stability

A forced path exposes two endpoints. Two links between the same pair of paths close a subtour if other paths remain. For pieces where each endpoint needs one more link and the maximum remaining degree exceeds 12, the solver enumerates these forbidden pairs. It divides their count by the number of exposed endpoints.

At a ratio of 0.38 or higher, five workers share learned constraints after batches of 80, 100, 125 and 156 conflicts. Each worker imports the completed batches in lane order, then explores independently for up to 6,400 more conflicts. A ratio above 0.45 selects the original initial activities. The intermediate range uses a common seed offset of 216. These thresholds and schedules were tuned on FHCP. The original asynchronous search can use the remaining attempt budget.

The district solver applies a cut constraint before enumerating local paths. For each boundary wire, it requires at least one of the other wires to be active. Together these clauses force at least two crossings. A boundary of exactly two wires forces both. The final cycle is checked on the original graph.

## Automatic periods

[PeriodSearch](src/periods.hpp) returns a validated `PeriodPlan` containing both permutations, the switching triples and the two period lengths. [Courses](src/courses.hpp) consumes that plan to build a tour. [Engine](src/orbit.hpp) records the periods after restoring the original edges of the piece.

One bit per alternating six-cycle selects between two matchings. The search finds the shortest feasible uniform cycle length for P, then the least common return time for its complement B, re-solving both orientations together. The C++ implementation uses CPU enumeration and its own SAT engine. The CUDA kernels handle the other boundary and frontier calculations.

Both searches check periods from 1 through 16 on networks with up to 300 regions. C++ caps enumeration at 65,536 simple orbits per length and SAT at 50,000 conflicts per candidate. If a limit interrupts discovery, the solver can fall back to other methods. The `periods` field records restored components on the successful attempt. The closure of the final tour is checked on the original graph.

The [native test](../tests/test_native_periods.py) compares the C++ results with exhaustive orientations on synthetic networks. Run it with the Python dependencies and g++ with OpenMP support from the repository root.

~~~powershell
python -m unittest discover -s tests -p test_native_periods.py
~~~
