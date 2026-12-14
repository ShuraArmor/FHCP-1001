# FHCP-1001

**Verified Hamiltonian cycles for all 1,001 graphs in the FHCP Challenge Set.** This repository contains the solver source, two full sets of cycle witnesses, per-graph timing records, a Python verifier and controlled experiments on difficult instances.

The central idea is to recover how a region can be traversed and to search over compatible regional choices. Some inputs admit an additional reduction to periodic covers. The solver can then join cycles by local switches or use their structure to constrain Boolean search. The solver receives a graph, with no previously solved tour as input.

[Algorithm](docs/method.md) | [Run the experiments](docs/reproduction.md) | [Individual timings](results/all_runs.csv) | [GPU experiments](experiments/gpu/README.md) | [中文说明](docs/zh.md)

## Recorded full-set results

| Input order | Verified cycles | Within 5 s | Median per graph | Slowest | Sum of solver times |
|---|---:|---:|---:|---:|---:|
| Original | 1,001 / 1,001 | 1,001 | 17.832 ms | 3.467 s | 94.55 s |
| Vertex and edge order shuffled | 1,001 / 1,001 | 1,000 | 21.771 ms | 5.404 s | 107.12 s |

Both runs used the [complete hybrid solver](src/complete.cpp) on an Intel Core i7-8750H with a GeForce GTX 1060 6 GB. Timings start with each graph in memory and include preprocessing, any device execution and transfers, search, retries and reconstruction. They exclude one-time initialization, disk I/O and independent verification. The original run needed no retries. Graph 592 needed a second attempt in the shuffled run. These are observations from development on this benchmark. Other runs can differ.

The [original](results/complete1.xz) and [reordered](results/complete_perm.xz) archives store every tour as choices among unvisited neighbors. The verifier reconstructs the raw logs from the supplied graphs and checks their SHA-256 digests before validating the cycles. The separate GPU prototype below was developed later. It did not produce these full-set times.

## Verify without a GPU

Obtain the original graph1.hcp through graph1001.hcp files from the [Flinders Hamiltonian Cycle Project](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/). Pass the directory containing the files to Python 3.11 or later, with assertions enabled.

~~~sh
python tools/verify.py /path/to/FHCP
~~~

The verifier uses only the standard library. It checks input ordering, reverses the external relabeling, checks each vertex exactly once and checks all edges including closure. It also checks the experimental witnesses and the reduced switch certificate. The repository does not include the official input files or official answers. See [reproduction instructions](docs/reproduction.md) to run the solver.

## Evidence for the regional search policy

The [StructHCP preprint, Table 5](https://arxiv.org/pdf/2610.14780#page=8) reports 17 instances left outside its combined coverage. In our analysis the difficult subproblems in these graphs fall into three groups. Nine have matching normalized 84-region transition tables. Seven have isomorphic 140-region tables. Graph 960 admits a 210-region cover with 21 small cycles that can be joined in ten switches.

We selected all 62 graphs whose original final branch was transit or courses. We randomly reordered their vertices and edges again, then compared two policies inside one instrumented executable with a five-second target per graph.

| Cohort | Full policy | Weakened policy |
|---|---:|---:|
| 17 instances from Table 5 | 17 / 17 | 0 / 17 |
| Other 45 selected instances | 45 / 45 | 37 / 45 |
| All selected instances | 62 / 62 | 37 / 62 |

The intervention weakens connectivity feedback, suppresses merging and replaces periodic grouping with generic Boolean searches. It changes multiple mechanisms and their scheduling. See [paired observations](evidence/priority/paired_verified.csv) and [protocol](evidence/priority/plan.md). These are previously studied instances with repeated structure. They do not constitute independent evidence of generalization to new graph families.

## Scope and provenance

This is a benchmark-specific hybrid witness finder. It uses structural recognition, bounded search, constraint propagation, conflict learning and GPU dynamic programming. A failed attempt means unknown. We make no claim to solve the general Hamiltonian decision problem in polynomial time, prove nonexistence or establish a hardware-normalized world record.

[Haythorpe and Johnson](https://arxiv.org/abs/1702.02623) had already identified the Stedman origin of the difficult competition instances. We focus on recovering and exploiting regional structure directly from graph input. See [related work and limitations](docs/method.md). Development and analysis were assisted by OpenAI Codex.

No open-source license has been selected for this release.
