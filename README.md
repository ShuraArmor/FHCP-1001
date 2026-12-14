# FHCP-1001

**In 94.55 seconds of total solver time, FHCP-1001 solved all 1,001 challenge graphs, including the 17 that three other solvers collectively missed.** An independent checker verified every Hamiltonian cycle against the original graph, down to the closing edge.

[The AI collaboration](#how-i-worked-with-ai-to-solve-all-1001-graphs) · [Verify the cycles](#verify-without-a-gpu) · [Reproduce the runs](docs/reproduction.md) · [Algorithm](docs/method.md) · [Audit the solver](docs/audit.md) · [中文说明](docs/zh.md)

## FHCP Challenge Set results

| FHCP Challenge Set | Solved / 1,001 | Coverage | Unsolved | Solved in ≤10 s each | Median per solve |
|:---|---:|---:|---:|---:|---:|
| **[FHCP-1001](results/all_runs.csv)** | **1,001** | **100%** | **0** | **1,001** | **17.83 ms** |
| [2016 winning submission](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) · Cohen & Coudert | 985 | 98.4% | 16 | — | — |
| [Union of the three solvers below](https://arxiv.org/pdf/2610.14780#page=6) | 984 | 98.3% | 17 | — | — |
| [HCup](https://arxiv.org/pdf/2610.14780#page=6) · outside-mergecutset | 937 | 93.6% | 64 | — | — |
| [Cut-set CEGAR](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SAT.2025.24) · all | 937 | 93.6% | 64 | 563 | 4.24 s |
| [StructHCP](https://arxiv.org/abs/2610.14780) | 826 | 82.5% | 175 | 617 | 2.69 s |

**FHCP-1001 covered 16 more graphs than the competition winner and 17 more than the three-solver union.** The [17 graphs](evidence/StructHCP-table5-17.csv) took **20.21 s combined** in our original run. The slowest of those 17 took **2.53 s**.

The [official result](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) records a historical submission. The [StructHCP preprint, Tables 1 and 5](https://arxiv.org/pdf/2610.14780#page=6) supplies the three configurations, their union, timing profiles and remaining cases. A union counts a graph if any member solved it. The 1,800 s cutoff in the SAT studies is a per-graph budget. Dashes mark missing or inapplicable timing data. Medians cover successful runs only. Hardware, timing boundaries and budgets differ, so the table supports a coverage comparison and gives timing context. It cannot establish a controlled speedup.

## How I worked with AI to solve all 1,001 graphs

*By ShuraArmor, with AI assistance from OpenAI Codex*

**Could a Hamiltonian cycle emerge as a stable state of a dynamical system?** I pictured every edge carrying a value that changed as the whole graph evolved. If the system settled, the edges of one cycle would read 1 and all the others 0. A small random perturbation might lead to a different cycle. I wanted to know what rules could make that happen, and whether a GPU could let those interactions happen in parallel.

There was a catch. Give every vertex exactly two active edges and you can still end up with a dozen disconnected loops. Every vertex looks right. How could a choice in one corner of the graph respond to a loop closing somewhere else?

That question guided my work with Codex. I asked it to keep several local possibilities alive, let global connectivity influence which ones survived, and test the ideas on increasingly irregular graphs. Codex proposed rules, wrote code, ran experiments and analyzed failures. I chose the FHCP Challenge Set as our test and asked Codex to keep going until **we had a verifiable cycle for every graph in the set.**

As the solved count climbed, I kept asking Codex what had helped and where the solver was still getting stuck. On some of those graphs, the useful choice turned out to be a route through a whole region. If a set of routes trapped us in a small loop, we could learn a constraint that forced a way out the next time. That was a concrete way for global connectivity to change a local decision.

[Graph 960](evidence/priority/certificate960.json) shows how the idea changed along the way. In the reduced graph, it found 21 loops. Each successful switch joined three loops into one. The search visited 166 distinct states before finding this sequence of ten switches.

**21 → 19 → 17 → 15 → 13 → 11 → 9 → 7 → 5 → 3 → 1**

Once we had [1,001 verified cycles](results/all_runs.csv), I asked Codex to test how much the original idea had contributed. In a [paired experiment](#what-made-the-difference-on-the-17-graphs), weakening connectivity feedback, cycle merging and periodic grouping together took the solver from 17 successes to zero on the 17 hard cases. That tells us the combination mattered under those conditions. We still need to isolate each mechanism.

The released solver also relies on explicit search, conflict learning and rules tuned to FHCP. My original question remains open. Can we design dynamics that settle into a single cycle on their own, then steer them toward a different one with the turn of a dial?

## What happens when the inputs change?

| Run on the same machine | Verified within 15 s | Slowest graph | Sum of solver times |
|:---|---:|---:|---:|
| [v1.0.0 · original order](results/complete1.xz) | **1,001 / 1,001** | 3.467 s | **94.55 s** |
| [v1.0.0 · shuffled vertices and edges](results/complete_perm.xz) | **1,001 / 1,001** | 5.404 s | 107.12 s |
| [Fresh GitHub build · original](evidence/audit/original.csv) | **1,001 / 1,001** | 8.542 s | 108.78 s |
| [Fresh GitHub build · shuffled](evidence/audit/permuted.csv) | **1,001 / 1,001** | 7.581 s | 115.67 s |
| [New graph order, labels, edge order and endpoint flips](evidence/audit/scrambled.csv) | **997 / 1,001** | 15.049 s | 246.75 s |

The first four runs used two input orders. The last run moved **every graph** to a different position and used a new random seed. Four graphs timed out. A [separate replay](evidence/audit/replay.csv) solved all four with their scrambled labels and edges unchanged. The table retains the original misses. [Audit protocol and limitations](docs/audit.md).

All rows use the [same solver source](src/complete.cpp) on an Intel Core i7-8750H and a GeForce GTX 1060 6 GB. The solver clock starts with each graph in memory and includes preprocessing, device work and transfers, search, retries and reconstruction, including time spent on misses. It excludes one-time initialization, file I/O and separate verification. The [later GPU prototype](experiments/gpu/README.md) was evaluated separately.

## How it finds a cycle

The solver looks for regions that can be traversed in several ways. Each local choice determines which connections remain available to neighboring regions. When a candidate closes into disconnected loops, the search can rule out a whole family of choices that would keep them apart. The [switch checker](evidence/priority/verify_certificate.py) replays the ten merges on graph 960.

The [hybrid algorithm](docs/method.md) chooses routines from the graph structure. It uses explicit search, conflict learning and GPU dynamic programming. We tuned it on this benchmark, including the choice of periods 10 and 14. The [solver input](src/field.hpp) consists of vertex and edge counts and edge endpoints. The archived tours are used by the checker. The [source-only test](tools/blind_run.py) runs a fresh build in a directory containing only the executable, three CUDA source files and the generated graph stream.

## Verify without a GPU

Obtain the original graph1.hcp through graph1001.hcp files from the [Flinders Hamiltonian Cycle Project](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). Pass the directory containing the files to Python 3.11 or later, with assertions enabled.

~~~sh
python tools/verify.py /path/to/FHCP
~~~

The verifier uses only the standard library. It checks input ordering, reverses the external relabeling, checks each vertex exactly once and checks all edges including closure. It also checks the experimental witnesses and the reduced switch certificate. The repository does not include the official input files or official answers. See [reproduction instructions](docs/reproduction.md) to run the solver.

## What made the difference on the 17 graphs?

We used a separate shuffle of these 17 inputs and tested the same ordered edges in each arm. The [full policy](evidence/priority/paired_verified.csv) solved all 17 in **18.25 seconds combined**. Weakening connectivity feedback, suppressing cycle merging and replacing periodic grouping with generic Boolean search left **zero** solved within the target.

| Same 17 inputs | Solved | Time target per graph | Median elapsed per attempt |
|:---|---:|---:|---:|
| **Full policy** | **17 / 17** | 5 s | **0.852 s** |
| [Weakened policy](evidence/priority/plan.md) | 0 / 17 | 5 s | 4.992 s |
| [HCup · five configurations](evidence/priority/portfolio.csv) | 0 / 17 | 10 s per worker | 10.020 s |
| [LKH 2.0.12 · three seeds](evidence/priority/lkh_run.csv) | 0 / 17 | 5 s per worker | 5.016 s |

This local test includes timeouts in the medians. The first two rows used the same instrumented binary, with one attempt per graph. HCup and LKH ran separate portfolios with concurrent workers, including startup and parsing. Their medians cover 85 and 51 worker attempts respectively. All external configurations passed three control graphs. The [protocol](docs/method.md#what-the-comparisons-establish) describes platform differences and limits on interpretation.

Across [all 62 selected graphs](evidence/priority/paired_verified.csv), the full policy solved 62 and the weakened policy solved 37. The intervention changed several mechanisms together. It measures their combined contribution. The 17 cases also share structure. Nine reduce to matching 84-region tables, seven to isomorphic 140-region tables, and graph 960 to a 210-region system. These results leave generalization to new graph families open.

## Scope and provenance

This is a benchmark-specific hybrid witness finder. It uses structural recognition, bounded search, constraint propagation, conflict learning and GPU dynamic programming. A failed attempt means unknown. We make no claim to solve the general Hamiltonian decision problem in polynomial time, prove nonexistence or establish a hardware-normalized world record.

[Haythorpe and Johnson](https://arxiv.org/abs/1702.02623) had already identified the Stedman origin of the difficult competition instances. We focus on recovering and exploiting regional structure directly from graph input. See [related work and limitations](docs/method.md).

No open-source license has been selected for this release.
