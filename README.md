# I guided AI to solve all 1,001 FHCP graphs

**We found a Hamiltonian cycle in every one of the 1,001 original FHCP graphs.** That’s 16 more than the winning submission in 2016. You can check all 1,001 cycles against the original graphs with Python and no GPU. After shuffling and canonicalization, [both Python and the revised C++ solver verified all 1,001](#full-set-results-by-version).

[中文说明](docs/zh.md) · [Check the cycles](#verify-without-a-gpu) · [Run the solver](#run-the-python-solver) · [How it started](#how-i-worked-with-ai-to-solve-all-1001-graphs)

## How many graphs did each method solve?

| Implementation or submission | Solved / 1,001 | Coverage | Within 10 s | Median per solve |
|:---|---:|---:|---:|---:|
| **[FHCP-1001 · Python + Numba CUDA, current](results/frontier-original.csv)** | **1,001** | **100%** | **965** | **290.034 ms** |
| [FHCP-1001 · C++ + CUDA, v1.0.0](results/all_runs.csv) | 1,001 | 100% | 1,001 | 17.832 ms |
| [2016 winners · Cohen & Coudert](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) | 985 | 98.4% | — | — |
| [Union of the next three configurations](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | — | — |
| [HCup · outside-mergecutset](https://arxiv.org/pdf/2610.14780#page=6) | 937 | 93.6% | — | — |
| [Cut-set CEGAR · all](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SAT.2025.24) | 937 | 93.6% | 563 | 4.24 s |
| [StructHCP](https://arxiv.org/abs/2610.14780) | 826 | 82.5% | 617 | 2.69 s |

[StructHCP, Table 1](https://arxiv.org/pdf/2610.14780#page=6) supplies the last three rows, including the timing data. The union counts each graph once. A dash indicates a missing or inapplicable statistic. Each median covers that method’s successful solves. Hardware, time limits and timing protocols differ, so the table cannot establish a head-to-head speedup.

## What happened on the 17 graphs all three missed?

The [17 graph IDs](evidence/StructHCP-table5-17.csv) come from [Table 5](https://arxiv.org/pdf/2610.14780#page=8). These figures use the same original-order runs as the first two rows above.

| Version | Verified | Within 10 s | Median | Slowest | Sum of times |
|:---|---:|---:|---:|---:|---:|
| Python, current | 17/17 | 4 | 12.894 s | 38.003 s (#983) | 235.30 s |
| C++ v1.0.0 | 17/17 | 17 | 0.822 s | 2.526 s (#788) | 20.21 s |

## Full-set results by version

| Version and input | Verified / 1,001 | Timed out | Within 10 s | Median | Slowest solve | Sum of times |
|:---|---:|---:|---:|---:|---:|---:|
| [Python · original](results/frontier-original.csv) | 1,001 | 0 | 965 | 290.034 ms | 38.003 s | 1,360.89 s |
| [C++ v1.0.0 · original](results/all_runs.csv) | 1,001 | 0 | 1,001 | 17.832 ms | 3.467 s | 94.55 s |
| [Python · shuffled, canonicalized](results/frontier-shuffled.csv) | 1,001 | 0 | 971 | 353.312 ms | 49.004 s | 1,234.95 s |
| [Revised C++ · shuffled, canonicalized](evidence/isomorphism/fresh/report.csv) | 1,001 | 0 | 1,001 | 39.876 ms | 7.002 s | 121.87 s |

The [previous Python run](results/auto-periods.csv) had a lower original-order median (167.272 ms). The new run solved the three outstanding shuffled cases, with a higher median on the original inputs. The two shuffled runs used seed 20261214, but the programs shuffle differently. Python shuffles within five batches. C++ shuffles the full set. [How we resolved three timeouts.](#python-with-automatic-periods)

On the original inputs, C++ was faster on 999 graphs. Both versions ran on an i7-8750H with a GTX 1060 6 GB. Python used five processes sharing the GPU and a **90 s soft limit** per graph. C++ processed one graph at a time and counted verified solves **within 15 s**. Python solver times overlap. [Timing details and exclusions](docs/reproduction.md#recorded-python-runs)

## Where did 10 and 14 come from?

The early solver used two fixed numbers. The [Python solver](fhcp/periods.py) now derives them from the graph. It looks for two ways to move between regions. In one, all loops have the same length. In the other, all starting states must return together. The solver tests lengths up to 16 on CPU or CUDA.

On [18 graphs](results/auto-periods.csv), including 8 of the 17 hard cases, it found **10 and 14** and used them to build a tour. [CPU and CUDA agreed](docs/reproduction.md#checking-the-18-periodic-cases) on all 18 pairs, including after shuffling and canonicalizing the GPU inputs. The other 9 hard cases used `transit`. On [small graphs we constructed](tests/test_periods.py), the same code found **(3, 3), (3, 9), (4, 12) and (5, 15)**. We checked each pair by trying every orientation on those small graphs.

## Run the Python solver

The [current source](fhcp) includes the [GPU kernels](fhcp/gpu.py) and [period search](fhcp/period_gpu.py) in Python. No C++ build is required. For the faster historical implementation, see the [v1.0.0 source](https://github.com/ShuraArmor/FHCP-1001/tree/v1.0.0/src) and [build instructions](https://github.com/ShuraArmor/FHCP-1001/blob/v1.0.0/docs/reproduction.md).

For a single-process run, use Python 3.12 and point the commands below at the directory containing the [FHCP graphs](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/).

~~~sh
python -m pip install -r requirements-cuda.txt
python -m fhcp /path/to/FHCP --device cuda --out run.jsonl
python tools/verify_python.py /path/to/FHCP run.jsonl
~~~

To repeat the five-process CUDA measurement, use a fresh output directory. The script checks the input digest and verifies the cycles after the workers finish.

~~~sh
python tools/benchmark.py /path/to/FHCP --out out/benchmark
~~~

The five workers took [314.77 s](results/frontier-original.json) on the original inputs and [301.69 s](results/frontier-shuffled.json) with `--scramble 20261214` and canonicalization. These are elapsed times from worker launch to exit. [Earlier measurements](docs/reproduction.md#five-process-replay) remain available.

For CPU only, install `requirements.txt` and use `--device cpu`. On a fresh install, the earlier fixed-period Python solver also passed all [17 hard cases](results/python-scrambled17.csv) after shuffling and canonicalization.

[Setup and timing details](docs/reproduction.md) · [How the solver chooses a method](fhcp/solver.py) · [Verify saved cycles](#verify-without-a-gpu) · [中文说明](docs/zh.md)

## How I worked with AI to solve all 1,001 graphs

I didn't major in math. A lot of the math here still goes over my head. I got into this because I was curious about emergence in complex systems. **Could a Hamiltonian cycle emerge on its own if you gave the graph the right rules?**

I pictured every edge carrying a value that changed as the whole graph evolved. If the system settled, the edges of one cycle would read 1 and all the others 0. A small random perturbation might lead to a different cycle. I wanted to know what rules could make that happen, and whether a GPU could let those interactions happen in parallel.

There was a catch. Give every vertex exactly two active edges and you can still end up with a dozen disconnected loops. Every vertex looks right. How could a choice in one corner of the graph respond to a loop closing somewhere else?

That question guided my work with Codex. I asked it to keep several local possibilities alive, let global connectivity influence which ones survived, and test the ideas on increasingly irregular graphs. Codex proposed rules, wrote code, ran experiments and analyzed failures. I chose the FHCP Challenge Set as our test and asked Codex to keep going until **we had a verifiable cycle for every graph in the set.**

As the solved count climbed, I kept asking Codex what had helped and where the solver was still getting stuck. On some of those graphs, the useful choice turned out to be a route through a whole region. If a set of routes trapped us in a small loop, we could learn a constraint that forced a way out the next time. That was a concrete way for global connectivity to change a local decision.

[Graph 960](evidence/priority/certificate960.json) shows how the idea changed along the way. In the reduced graph, it found 21 loops. Each successful switch joined three loops into one. The search visited 166 distinct states before finding this sequence of ten switches.

**21 → 19 → 17 → 15 → 13 → 11 → 9 → 7 → 5 → 3 → 1**

Once we had [1,001 verified cycles](results/all_runs.csv), I asked Codex to test how much the original idea had contributed. In a [paired experiment](#what-made-the-difference-on-the-17-graphs), weakening connectivity feedback, cycle merging and periodic grouping together took the solver from 17 successes to zero on the 17 hard cases. That tells us the combination mattered under those conditions. We still need to isolate each mechanism.

The released solver also relies on explicit search, conflict learning and rules tuned to FHCP. My original question remains open. Can we design dynamics that settle into a single cycle on their own, then steer them toward a different one with the turn of a dial?

## What happens when the inputs change?

### Python with automatic periods

We shuffled the order in each batch, relabeled vertices, reordered edges and flipped endpoints. We then canonicalized each graph and mapped every returned cycle back to the original labels. All three runs used seed 20261214 and a 90-second soft limit per graph.

| Run | Verified cycles | Unknown | Missing records |
|:---|---:|---:|---:|
| [Previous version, interrupted](results/shuffled-1.csv) | 945 | 3 | 53 |
| [Previous version, full rerun](results/shuffled-2.csv) | 998 | 3 | 0 |
| **[Current version, full run](results/frontier-shuffled.csv)** | **1,001** | **0** | **0** |

### Why did the last three time out?

Each graph split into several pieces. In each case, search stalled on a piece with 829 vertices. The solver used to look for a narrow vertex order only on the entire graph. It now [checks the pieces too](fhcp/solver.py). When only a few vertices connect the processed part to the rest, the solver can keep the possible connections at that boundary and update them as it moves through the piece. It checks the local cycle and then checks the complete tour after joining the pieces.

All times below are seconds from the full runs. The old timeout columns give the time spent without finding a cycle. The 90-second limit and the test seed stayed the same.

| Graph | [Python original](results/frontier-original.csv) | [Old timeout 1](results/shuffled-1.csv) | [Old timeout 2](results/shuffled-2.csv) | [Python shuffled now](results/frontier-shuffled.csv) | [Revised C++ shuffled](evidence/isomorphism/fresh/report.csv) |
|---:|---:|---:|---:|---:|---:|
| 662 | 0.814 | 90.051 | 90.147 | **0.671** | 0.165 |
| 835 | 0.662 | 90.058 | 90.115 | **0.724** | 0.062 |
| 978 | 0.933 | 90.068 | 90.189 | **0.893** | 0.113 |

We also tested these three graphs [without canonicalization](docs/reproduction.md#three-graphs-without-canonicalization). All nine tours passed verification across three fresh permutations.

An [earlier 18-graph test](docs/reproduction.md#checking-the-18-periodic-cases) had a different timeout. Graph 761 reached 90.037 s. After we changed the SAT schedule, it solved in 5.617 s on that test and 5.892 s in the earlier full rerun. Neither that subset nor the [earlier 17-graph check](results/python-scrambled17.csv) included 662, 835 or 978.

In the first full-set shuffle, a worker stopped inside a PySAT MiniSat call. The 53 missing records include the graph in progress. Each row reports an independent run. [Commands and archived tours](docs/reproduction.md#five-process-replay)

### Historical C++ experiments

The following stress tests have timing and verification reports. Only the two v1.0.0 archives linked as `.xz` below include every tour for independent replay.

**The updated C++ solver verified 1,001/1,001 on the exact permutation where v1.0.0 scored 997/1,001.** The [default run](evidence/isomorphism/native/report.csv) solved every graph on its first attempt in 84.75 s combined, with a maximum of 2.588 s. With `--canonical`, the original graphs and two independently shuffled sets produced the same 1,001 input hashes after alignment. Each set was solved separately. The historical shuffle took **117.08 s** including normalization and inverse mapping, with a maximum of **3.039 s**. A second shuffle took **121.87 s**. See the [new results, source changes and commands](docs/isomorphism.md).

### Historical results for v1.0.0

| Run on the same machine | Verified within 15 s | Slowest graph | Sum of solver times |
|:---|---:|---:|---:|
| [v1.0.0 · original order](results/complete1.xz) | **1,001 / 1,001** | 3.467 s | **94.55 s** |
| [v1.0.0 · shuffled vertices and edges](results/complete_perm.xz) | **1,001 / 1,001** | 5.404 s | 107.12 s |
| [Fresh GitHub build · original](evidence/audit/original.csv) | **1,001 / 1,001** | 8.542 s | 108.78 s |
| [Fresh GitHub build · shuffled](evidence/audit/permuted.csv) | **1,001 / 1,001** | 7.581 s | 115.67 s |
| [New graph order, labels, edge order and endpoint flips](evidence/audit/scrambled.csv) | **997 / 1,001** | 15.049 s | 246.75 s |

The first four runs used two input orders. The last run moved **every graph** to a different position and used a new random seed. Graphs 668, 710, 971 and 974 timed out. A [separate replay](evidence/audit/replay.csv) solved all four with their scrambled labels and edges unchanged. The table retains the original misses. [Audit protocol and limitations](docs/audit.md).

The five historical rows used the [v1.0.0 solver](https://github.com/ShuraArmor/FHCP-1001/tree/v1.0.0/src) on an Intel Core i7-8750H and a GeForce GTX 1060 6 GB. The solver clock starts with each graph in memory and includes preprocessing, device work and transfers, search, retries and reconstruction, including time spent on misses. It excludes one-time initialization, file I/O and separate verification. The [later GPU prototype](experiments/gpu/README.md) was evaluated separately.

## How the original solver finds a cycle

The solver looks for regions that can be traversed in several ways. Each local choice determines which connections remain available to neighboring regions. When a candidate closes into disconnected loops, the search can rule out a whole family of choices that would keep them apart. The [switch checker](evidence/priority/verify_certificate.py) replays the ten merges on graph 960.

The archived [C++ algorithm](docs/method.md) chooses routines from the graph structure. It uses explicit search, conflict learning and GPU dynamic programming. We tuned it on this benchmark, including the choice of periods 10 and 14. The [solver input](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/field.hpp) consists of vertex and edge counts and edge endpoints. The archived tours are used by the checker. The [source-only test](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/tools/blind_run.py) runs a fresh build in a directory containing only the executable, three CUDA source files and the generated graph stream.

## Verify without a GPU

Obtain the original graph1.hcp through graph1001.hcp files from the [Flinders Hamiltonian Cycle Project](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). Pass the directory containing the files to Python 3.11 or later, with assertions enabled.

To check the current Python results, run

~~~sh
python tools/verify_python.py /path/to/FHCP results/frontier-original.jsonl.xz --fhcp --check-archive
python tools/verify_python.py /path/to/FHCP results/frontier-shuffled.jsonl.xz --fhcp --check-archive
~~~

This checks the input order, bundled Python checksums and every cycle in the selected log. Times are read from that log. Only a fresh run measures elapsed time on your machine.

To check the original C++ runs and historical experiments, run

~~~sh
python tools/verify.py /path/to/FHCP
~~~

Both verifiers use only the standard library. The native sources and build scripts are archived separately. The historical verifier checks input ordering, reverses the external relabeling, checks each vertex exactly once and checks all edges including closure. It also checks the experimental witnesses and the reduced switch certificate. [An optional check](docs/reproduction.md#historical-c-release) verifies the archived sources against the original manifest. The repository does not include the official input files or official answers. See [reproduction instructions](docs/reproduction.md) to run the solver.

## What made the difference on the 17 graphs?

This [C++ comparison](evidence/priority/plan.md) used a separate shuffle of these 17 inputs and the same ordered edges in each arm. The [full policy](evidence/priority/paired_verified.csv) solved all 17 in **18.25 seconds combined**. Weakening connectivity feedback, suppressing cycle merging and replacing periodic grouping with generic Boolean search left **zero** solved within the target.

| Same 17 inputs | Solved | Time target per graph | Median elapsed per attempt |
|:---|---:|---:|---:|
| **Full policy** | **17 / 17** | 5 s | **0.852 s** |
| [Weakened policy](evidence/priority/plan.md) | 0 / 17 | 5 s | 4.992 s |
| [HCup · five configurations](evidence/priority/portfolio.csv) | 0 / 17 | 10 s per worker | 10.020 s |
| [LKH 2.0.12 · three seeds](evidence/priority/lkh_run.csv) | 0 / 17 | 5 s per worker | 5.016 s |

This local test includes timeouts in the medians. The first two rows used the same instrumented binary, with one attempt per graph. HCup and LKH ran separate portfolios with concurrent workers, including startup and parsing. Their medians cover 85 and 51 worker attempts respectively. All external configurations passed three control graphs. The [protocol](docs/method.md#what-the-comparisons-establish) describes platform differences and limits on interpretation.

Across [all 62 selected graphs](evidence/priority/paired_verified.csv), the full policy solved 62 and the weakened policy solved 37. The intervention changed several mechanisms together. It measures their combined contribution. The 17 cases also share structure. Nine reduce to matching 84-region tables, seven to isomorphic 140-region tables, and graph 960 to a 210-region system. These results leave generalization to new graph families open.

## Further reading

The solver looks for a cycle within a time budget. If it runs out of time, the question of whether a cycle exists stays open.

[Haythorpe and Johnson](https://arxiv.org/abs/1702.02623) had already identified the Stedman origin of the difficult competition instances. We focus on recovering and exploiting regional structure directly from graph input. See [related work and limitations](docs/method.md).

No open-source license has been selected for this release.
