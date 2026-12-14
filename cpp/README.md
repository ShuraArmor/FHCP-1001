# C++ and CUDA solver

This is the [revised engine](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8/src) with a Windows build script and a Python standard-library runner. It produced the [current native results](../results/native.csv). The original [v1.0.0](https://github.com/ShuraArmor/FHCP-1001/tree/v1.0.0/src) timings belong to a different revision.

## Build and run

The recorded run used 64-bit Windows, MinGW-w64 g++ 13.2.0 with OpenMP, CUDA Toolkit 11.8, NVRTC and a GTX 1060 6 GB. Put g++, nvcc and the CUDA runtime DLLs on PATH. The kernels compile at startup for `compute_61` in [device.hpp](src/device.hpp). Other toolkits or devices may require a different target. The [Python solver](../docs/reproduction.md) also has a CPU path.

From the repository root, use PowerShell and the original FHCP directory containing graph1.hcp through graph1001.hcp.

~~~powershell
.\cpp\build.ps1
python cpp/run.py D:\FHCP --ids 1 788 960 --out out/sample.jsonl
python cpp/run.py D:\FHCP --out out/native.jsonl
python tools/verify_python.py D:\FHCP out/native.jsonl --fhcp --csv out/native.csv
~~~

Choose a new output file each time. [run.py](run.py) packs the graphs in a temporary directory, launches one process with passive OpenMP waiting, converts zero-based tours to one-based JSONL and checks the edges against the input. The native process reads a stream of graphs, with no filenames or official solutions. Keep the three .cuh files in src for runtime compilation.

## Source map

| Start here | Purpose |
|---|---|
| [complete.cpp](src/complete.cpp), [orbit.hpp](src/orbit.hpp) | Attempt budget, deterministic retries and selection of methods |
| [field.hpp](src/field.hpp), [cuts.hpp](src/cuts.hpp) | Forced edges and two-edge cuts |
| [device.hpp](src/device.hpp), [region.cuh](src/region.cuh) | GPU buffers, compilation and boundary transitions |
| [rooms.hpp](src/rooms.hpp), [transit.hpp](src/transit.hpp) | Local traversals and connections between regions |
| [courses.hpp](src/courses.hpp) | Periodic transitions and merging cycles |

The C++ periodic branch tests lengths 10 and 14. [Python](../fhcp/periods.py) derives candidate lengths from the graph. The two versions also use different search schedules. Both use explicit search with limits. A missing tour leaves the instance undecided.
