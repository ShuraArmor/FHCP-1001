# Reproducing the numbers

All results refer to the [FHCP Challenge Set](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). This dataset guided development. The shuffle tests use the same graphs under different labels. They measure sensitivity to presentation and do not establish generalization to unseen graph families.

The [official download page](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) provides two 7z files. Use separate folders for graphs and reference tours. Only the alternative-cycle comparison needs the second file.

| Archive | SHA-256 | Expected files after extraction |
|---|---|---|
| FHCPCS.7z | `2f86aaf525977d1e45f1270c06d8153f3d84d32bd391b4058764c3c85db04f79` | graph1.hcp through graph1001.hcp |
| FHCPCS_sols.7z | `bf8d7259d43bec6b4ed8a4d42a8ec06e86e1fafd87bfcdee24d793d5572eda08` | graph1.hcp.tou through graph1001.hcp.tou |

These hashes identify the downloaded files. The verifier checks the [uncompressed graph stream](../results/input_hash.txt) in the original vertex and edge order.

## Repeatability

Build [e924f23](https://github.com/ShuraArmor/FHCP-1001/tree/e924f234136b37c1a8f1a9f7263ffa155dfa599d) used the same Windows machine, compiler flags and GTX 1060 as the single-run benchmark below. One clean build produced all five full-set logs and eight stress logs. The SHA-256 of the local executable was `7a303bf78a66e0ace2eef491fc17ce40f4cd440c9a916c39901493ae230290f4`. Each run launched a fresh native process, and the runner verified every cycle before starting the next process. The full runs used all 1,001 graphs in original order. The stress runs took place between full runs 3 and 4.

All 5,005 full-set records and 120 stress records passed verification. Median wall time across full runs was 123.99 s. The [summary](../results/repeats.csv) gives the native process time, sum, median and maximum of per-graph times, slowest graph, count within ten seconds and extra attempts for each run. The retry count is the sum of `attempts - 1` across graphs. Graph 919 took three attempts in the first run. Parallel work and other activity on the host can affect timings and search order.

An earlier build (1bbd321) returned 58 of 60 tours in four runs of the 15-graph subset. Graphs 888 and 904 each exhausted their three attempts once. On an intermediate build (e594d6f), graph 1001 took 14.52 s in one full run. After adding the district cut rule, it completed in 0.938, 0.910, 0.828, 0.733 and 1.034 s in the five full runs. These are observations on the same graph set used for development.

### Verify the archived replays

The [archive](../results/repeats.tar.xz) stores JSONL tours and a process timing JSON for each run. From the repository root, use Python 3.12 with the directory containing the original .hcp files.

~~~powershell
python tools/verify_repeats.py D:\FHCP
~~~

The [verifier](../tools/verify_repeats.py) checks the graph digest and archive checksums, then reads each run without extracting files. It checks the expected graph order and every edge including closure, and compares the recomputed summaries with [repeats.csv](../results/repeats.csv). Process wall time comes from the recorded process timer. The sum of per-graph times measures a different interval.

### Repeat the solves

Follow the [native prerequisites](../cpp/README.md#build-and-run). Set `$graphs` to the folder containing the original .hcp files and choose a new output directory each time.

~~~powershell
$graphs = 'D:\FHCP'
$ids = 710,725,993,392,566,595,651,677,678,744,761,960,888,899,904
.\cpp\build.ps1
$out = 'out/fresh'
foreach ($i in 1..5) {
    python cpp/run.py $graphs --out "$out/full-$i.jsonl"
    if ($LASTEXITCODE) { throw "Full run $i failed" }
    if ($i -eq 3) {
        foreach ($j in 1..8) {
            python cpp/run.py $graphs --ids $ids --out "$out/stress-$j.jsonl"
            if ($LASTEXITCODE) { throw "Stress run $j failed" }
        }
    }
}
~~~

## Timing

| Run | Verified | Median | Maximum | Sum of solves | Wall time |
|---|---:|---:|---:|---:|---:|
| [C++ automatic periods](../results/native-auto.csv) | 1,001 | 23.078 ms | 3.411 s (#1001) | 104.03 s | [107.13 s](../results/native-auto.json) |
| [Python MiniSatGH](../results/python-gh.csv) | 1,001 | 269.199 ms | 52.966 s (#998) | 1,411.02 s | [370.10 s](../results/python-gh.json) |
| [C++ fixed periods, original](../results/native.csv) | 1,001 | 20.193 ms | 3.212 s (#1001) | 94.85 s | [97.41 s](../results/native.json) |
| [Prior Python, original](../results/frontier-original.csv) | 1,001 | 290.034 ms | 38.003 s (#983) | 1,360.89 s | [314.77 s](../results/frontier-original.json) |
| [Prior Python, shuffled and canonicalized](../results/frontier-shuffled.csv) | 1,001 | 353.312 ms | 49.004 s (#944) | 1,234.95 s | [301.69 s](../results/frontier-shuffled.json) |
| [C++ v1.0.0, original](../archive/results/all_runs.csv) | 1,001 | 17.832 ms | 3.467 s | 94.55 s | — |

The first two rows use the original inputs and the source archived at [18622fa](https://github.com/ShuraArmor/FHCP-1001/tree/18622fa40a912987156b7257b1c4e40617dd8e35). The C++ run used a source-only checkout containing the solver and independent verifier. The next three are from [5ac4f4c](https://github.com/ShuraArmor/FHCP-1001/tree/5ac4f4c2e0003838d0c77e91f0294d164da6f844). See the [Windows replay audit](reproduction.md#windows-replay-audit) for the change in Python SAT backend.

The [native runner](../cpp/run.py) times one process from launch to exit, including CUDA initialization, reading packed input and writing raw tours. The timer excludes packing, conversion to JSONL and independent verification. [complete.cpp](../cpp/src/complete.cpp) starts the per-graph clock after reading each graph and stops it before writing its tour. Every graph in the automatic-period C++ run took one attempt. Up to three attempts are possible, with a five-second soft budget per attempt and a 15-second scoring threshold.

The [Python benchmark](reproduction.md#five-process-replay) measures five concurrent workers sharing the same GPU. Wall time includes worker startup, reading graph files, internal checks and output. The separate verifier runs afterward. Worker times overlap. Both versions ran on an i7-8750H and a GTX 1060 6 GB. Each row reports an individual run. The C++ and Python implementations use different search backends and timing boundaries.

Use `python tools/verify_python.py GRAPHS results/native-auto.jsonl.xz --fhcp --check-archive` to verify the recorded tours and print timing statistics. Replace the log name with `python-gh.jsonl.xz` under results for Python. [Build C++](../cpp/README.md) or [run Python](reproduction.md) to time a fresh solve.

## Counting alternatives

Use both extracted directories from the table above.

~~~sh
python tools/compare.py /path/to/graphs /path/to/solutions
~~~

The [comparison script](../tools/compare.py) checks the input digest and [recorded log hashes](../results/checksums.sha256), reconstructs both v1.0.0 logs, and verifies all the tours, including the official examples. Run it from the repository root with Python 3.12. No solver dependencies or GPU are required. It checks every row of [comparison.csv](../results/comparison.csv). Add `--csv out.csv` to write a separate table.

For each graph the checker requires one visit per vertex and a valid closing edge. It restores original labels, rotates each cycle to start at vertex 1 and chooses the direction with the smaller neighbor second. It removes the official tour and counts each remaining cycle once per graph. Symmetric tours with different original edge sets remain distinct. Counts across runs are unions. A zero means the archive has no other verified tour for that graph.

| Column | Included runs | Graphs with alternatives | Alternatives | On the 17 |
|---|---|---:|---:|---:|
| native | C++ automatic periods | 675 | 675 | 16 |
| python_original | Python MiniSatGH | 682 | 682 | 17 |
| current | Both benchmark runs | 703 | 1,323 | 31 |
| all_python | All 14 Python logs including partial runs and subsets | 713 | 3,697 | 119 |
| all_native | Four C++ runs including the two v1.0.0 logs | 713 | 2,440 | 55 |
| previous | Archive from 5ac4f4c | 715 | 5,033 | 150 |
| combined | All 18 logs, deduplicated per graph | 715 | 5,895 | 170 |

The 18-log comparison is frozen at 18622fa. The repeatability archive is separate. Only successful records enter these counts. The 17 are the [fixed IDs](../archive/evidence/StructHCP-table5-17.csv) missed by all three configurations in [StructHCP, Table 5](https://arxiv.org/pdf/2610.14780#page=8). They are related instances. Their solve times sum to 24.02 seconds for C++ and 285.57 seconds for Python in the 18622fa benchmarks. The two benchmark runs add 862 distinct alternatives to the previous archive, including 20 on these 17 graphs.
