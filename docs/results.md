# Reproducing the numbers

All results refer to the [FHCP Challenge Set](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). This dataset guided development. The shuffle tests use the same graphs under different labels. They measure sensitivity to presentation and do not establish generalization to unseen graph families.

## Timing

| Run | Verified | Median | Maximum | Sum of solves | Wall time |
|---|---:|---:|---:|---:|---:|
| [C++ revised, original](../results/native.csv) | 1,001 | 20.193 ms | 3.212 s (#1001) | 94.85 s | [97.41 s](../results/native.json) |
| [Python, original](../results/frontier-original.csv) | 1,001 | 290.034 ms | 38.003 s (#983) | 1,360.89 s | [314.77 s](../results/frontier-original.json) |
| [Python, shuffled and canonicalized](../results/frontier-shuffled.csv) | 1,001 | 353.312 ms | 49.004 s (#944) | 1,234.95 s | [301.69 s](../results/frontier-shuffled.json) |
| [C++ v1.0.0, original](../archive/results/all_runs.csv) | 1,001 | 17.832 ms | 3.467 s | 94.55 s | — |

The [native runner](../cpp/run.py) times one process from launch to exit, including CUDA initialization, reading packed input and writing raw tours. The timer excludes packing, conversion to JSONL and independent verification. [complete.cpp](../cpp/src/complete.cpp) starts the per-graph clock after reading each graph and stops it before writing its tour. Each graph in this run took one attempt. Up to three attempts are possible, with a five-second soft budget per attempt and a 15-second scoring threshold.

The [Python benchmark](reproduction.md#five-process-replay) measures five concurrent workers sharing the same GPU. Wall time includes worker startup, reading graph files, internal checks and output. The separate verifier runs afterward. Worker times overlap. Both versions ran on an i7-8750H and a GTX 1060 6 GB. Neither timing comparison isolates the effect of language or GPU acceleration. All times are observations from individual runs.

Use `python tools/verify_python.py GRAPHS results/native.jsonl.xz --fhcp --check-archive` to verify the recorded tours and print timing statistics. Replace the log name with `frontier-original.jsonl.xz` or `frontier-shuffled.jsonl.xz` under results for Python. [Build C++](../cpp/README.md) or [run Python](reproduction.md) to time a fresh solve.

## Counting alternatives

Download the graph and solution archives using the two links on the [official FHCP page](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). Extract them into separate folders. The reference archive FHCPCS_sols.7z used here had SHA-256 `bf8d7259d43bec6b4ed8a4d42a8ec06e86e1fafd87bfcdee24d793d5572eda08`.

~~~sh
python tools/compare.py /path/to/graphs /path/to/solutions
~~~

The [comparison script](../tools/compare.py) checks the input digest and [recorded log hashes](../results/checksums.sha256), reconstructs both v1.0.0 logs, and verifies all the tours, including the official examples. Run it from the repository root with Python 3.12. No solver dependencies or GPU are required. It checks every row of [comparison.csv](../results/comparison.csv). Add `--csv out.csv` to write a separate table.

For each graph the checker requires one visit per vertex and a valid closing edge. It restores original labels, rotates each cycle to start at vertex 1 and chooses the direction with the smaller neighbor second. It removes the official tour and counts each remaining cycle once per graph. Symmetric tours with different original edge sets remain distinct. Counts across runs are unions. A zero means the archive has no other verified tour for that graph.

| Column | Included runs | Graphs with alternatives | Alternatives | On the 17 |
|---|---|---:|---:|---:|
| python_original | Python original | 673 | 673 | 16 |
| python_shuffled | Python shuffled | 670 | 670 | 16 |
| native | Revised C++ original | 673 | 673 | 16 |
| python_pair | Both current Python runs | 699 | 1,318 | 32 |
| current | Python pair and revised C++ | 709 | 1,945 | 46 |
| all_python | All 13 Python logs, including partial and subset runs | 712 | 3,315 | 107 |
| previous | All Python logs and both C++ v1.0.0 runs | 715 | 4,493 | 137 |
| combined | Previous collection and revised C++ | 715 | 5,033 | 150 |

Only successful records enter these counts. The 17 are the [fixed IDs](../archive/evidence/StructHCP-table5-17.csv) missed by all three configurations in [StructHCP, Table 5](https://arxiv.org/pdf/2610.14780#page=8). They are related instances. For the revised C++ run their solve times sum to 22.62 seconds. The total of 5,033 measures diversity across saved runs and versions. It is neither an exhaustive count nor a uniform sampling result.
