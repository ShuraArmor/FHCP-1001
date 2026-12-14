# Can the solver see the answer?

> Historical C++ experiment. Use the [matching source tree](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8) for the commands and timings below.

The [v1.0.0 solver](https://github.com/ShuraArmor/FHCP-1001/tree/66a4910ece89091d339b5e853439cacc369459c4/src) was developed on the FHCP Challenge Set. We inspected how the executable gets its input, then built and ran it again without copying any result archives into its build or run directory. These checks found no evidence of stored-tour lookup or routing by graph number. They do not prove performance on unseen families.

## Follow the data

| Question | What the published source does |
|:---|:---|
| What does the executable read? | [complete.cpp](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/complete.cpp) opens the binary graph stream. [G::read](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/field.hpp) reads vertex and edge counts followed by pairs of endpoints. [device.hpp](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/device.hpp) reads three CUDA kernels for runtime compilation. |
| Is a problem number used to pick a solution? | The executable numbers graphs in arrival order. The graph object stores that counter. [cuts.hpp](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/cuts.hpp) copies it to pieces and [compact.hpp](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/compact.hpp) initializes a smaller graph's ID. We found no branch, seed or solution lookup based on that field. |
| What chooses a branch? | [Engine](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/orbit.hpp) tests forced edges, degrees, graph size, cuts and boundary width. [Transit](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/transit.hpp) constructs links between local traversals. [Courses](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/courses.hpp) searches over alternating matchings on the supplied graph. |
| Where are the answers? | [results](../archive/results) holds compressed output logs, including the two full sets of tours. [tours.py](../archive/tools/tours.py) reconstructs them for [verify.py](../archive/tools/verify.py). Neither program is part of solving a new input. [run.py](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/tools/run.py) builds fresh inputs, runs the solver and then checks its output. |
| What is tuned? | Recognition rules, branch order, seeds, limits, the six-choice representation and periods 10 and 14 were developed with access to the benchmark. Some instances share an isomorphic core. These are substantive specializations. |

## Repeat the input test

The reports on this page describe v1.0.0. Use [the original tag](https://github.com/ShuraArmor/FHCP-1001/tree/v1.0.0) for the old solver, or see [the revised solver and permutation tests](isomorphism.md) for current results.

Use the [Windows build environment](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/docs/reproduction.md#build-and-run) and the original graph files. Only the files in `src/` and the standalone script below are needed from this repository. Set `$G` to the input directory. Use a new output directory each time.

~~~powershell
python tools/blind_run.py $G --out out/audit
~~~

The [script](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/tools/blind_run.py) compiles the released C++ source with the flags in [build_complete.ps1](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/build_complete.ps1). It creates a temporary working directory containing just the new executable, three CUDA source files and a freshly generated binary graph stream. This separates files by directory without restricting operating system access.

1. Start with all 1,001 graph numbers and shuffle until none retains its original position.
2. Relabel the vertices, reorder the edges and randomly reverse their endpoint order. The graphs are undirected. The original graph number stays in the test harness.
3. Run the solver once on the entire stream. It has up to three attempts per graph. The script checks the 15-second scoring threshold even when the solver runs over.
4. Map every returned sequence back to the original labels. Require each vertex exactly once and verify every edge, including the last edge back to the first vertex. Report every miss. The script returns a nonzero status for incomplete coverage.

## Recorded results

The first two reports use the original [input hashes](../results/input_hash.txt). These runs were made from an anonymous GitHub checkout on the development machine. Hardware portability remains untested.

| Input | Within 15 s | Sum of solver times | Maximum | Report |
|:---|---:|---:|---:|:---|
| Original | 1,001 | 108.78 s | 8.542 s | [Rows](../archive/evidence/audit/original.csv) |
| Release shuffle | 1,001 | 115.67 s | 7.581 s | [Rows](../archive/evidence/audit/permuted.csv) |
| New permutation | 997 | 246.75 s | 15.049 s | [Rows](../archive/evidence/audit/scrambled.csv) |

The new test used Python 3.12.7 and seed `3651876939008592220`, selected after v1.0.0. The [run metadata](../archive/evidence/audit/scrambled.txt) records the binary input digest and process duration, including startup and writing solver output. The table instead sums per-graph timers, including failed attempts. The original and shuffled GitHub reruns each needed one retry, on graphs 948 and 815 respectively.

Graphs 974, 668, 971 and 710 each exhausted three attempts without a tour. We observed high system load during part of the run. The experiment does not isolate a cause. The 15-second threshold is a scoring rule. Periodic deadline checks allow small overruns.

## Replay the misses separately

~~~powershell
python tools/blind_run.py $G --misses-from evidence/audit/scrambled.csv --out out/replay
~~~

The optional replay uses the graph IDs of misses to generate the test set again. It preserves their scrambled vertex labels, edge order and endpoint orientations. The four graphs occupy positions 1–4 in a new process with a fresh build. The solver still receives only the graph stream.

| Graph | First position | First run | Separate replay |
|---:|---:|---:|---:|
| 974 | 73 | No tour | 6.428 s |
| 668 | 277 | No tour | 1.321 s |
| 971 | 311 | No tour | 1.220 s |
| 710 | 992 | No tour | 1.093 s |

All four replay cycles verified. These [replay results](../archive/evidence/audit/replay.csv) and [input digest](../archive/evidence/audit/replay.txt) remain separate from the 997 successes. The same inputs can yield different outcomes under time limits.

A correct cycle establishes existence on that graph. A timeout says nothing about nonexistence. Permuting a familiar graph helps detect reliance on input order, while preserving all its structural features. It cannot rule out every conceivable graph fingerprint or measure how the solver generalizes to unfamiliar graphs.
