# Regional transition systems

The current [C++](../cpp/src/periods.hpp) and [Python](../fhcp/periods.py) implementations derive the periods from the input. The [archived experiments](../archive) below used a [fixed-period C++ implementation](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8).

## What the program does

The baseline in [src](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8/src) operates on undirected graphs. Degree propagation marks edges required or unavailable. A proper cut with only two usable edges forces both, so parts can be separated and connected with mandatory virtual links. Different graph structures trigger different routines. These include a linear frontier algorithm, a narrow-boundary dynamic program on the GPU, high-degree reductions, a district solver and cooperative Boolean search.

On suitable pieces, [RoomSet](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/rooms.hpp) groups forced paths into regions. When low endpoints form an independent set and there are two more high endpoints than low endpoints, connecting the low endpoints internally consumes all but two high endpoints. A proper region must retain a way out. The code enumerates compatible traversals subject to work limits and tries to pair their exposed endpoints.

[Transit](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/transit.hpp) recognizes six choices per region. An arc connects two choices if the exit of one can reach the entrance of the other. The program chooses one traversal per region and tests whether those choices form a single directed cycle. A disconnected candidate can imply a constraint on a whole class of candidates. If a selected vertex remains in a proper component, at least one candidate providing a way out of that component must also be selected. A detected twofold symmetry may permit a smaller search. A lifted tour still has to close in the original graph.

## Why the period matters

For some inputs, outgoing and incoming ports form a bipartite graph of alternating six-cycles. Each has two matchings. A direction bit selects one matching for permutation P and its complement for B.

1. Try uniform P orbit lengths in ascending order. A length must divide the total number of traversal states. Each orbit fixes the direction bits along its path.
2. Keep the shortest feasible length. Try common return times for B in ascending order, allowing every divisor as an orbit length. Solve P and B jointly so the first P witness does not lock in a particular orientation.
3. Check exact P lengths and the least common multiple of the B lengths. Use the discovered P length to measure coverage and to decide whether three-way joins can reach one cycle.

The [bounded search](../cpp/README.md#automatic-periods) found (10, 14) on all 18 [C++ periodic cases](../results/native-auto.csv). Six alternative traversals per region are a structural condition of this branch. In the [original experiment](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/courses.hpp), 10 and 14 were fixed parameters.

A local three-way switch exchanges successors on three tails. If those tails belong to distinct cycles, cutting their three outgoing arcs and reconnecting them cyclically gives one cycle. Each such step reduces the count by two. Hence 21 cycles can become one in ten successful switches. A fixed 14-cycle cover cannot become one using only three-way switches, since a three-cycle preserves permutation sign. The solver therefore also tries partitions that preserve some periodic orbits while breaking others. This involves explicit backtracking and conflict learning.

On graph 960 a recorded reconstruction visited 166 distinct search states. The ten switches describe the successful path. The [certificate](../archive/evidence/priority/certificate960.json) and its [checker](../archive/evidence/priority/verify_certificate.py) verify the reduced transitions and replay the merges. A separate tour checker verifies full-graph witnesses.

## What the comparisons establish

- The [62-instance comparison](../archive/evidence/priority/paired_verified.csv) uses one five-second attempt per arm. Both arms retain the underlying reductions, solver, learning and fallback routines. The intervention changes the whole package. All 25 discordant pairs favor the full policy. Among the 37 joint successes it was faster on 20.
- On the 17 selected cases, five [HCup](https://github.com/FabianTUW/Hcup) configurations run concurrently with ten seconds each and three LKH 2.0.12 seeds run concurrently with five seconds each returned no witnesses. The two portfolios ran separately. HCup ran under Linux on WSL and LKH on Windows. The external clocks include startup and parsing. All configurations passed control graphs 1, 2 and 3. These tests are limited to the configurations and budgets in the scripts. They do not replicate all published systems or establish an intrinsic speed ratio.
- The 17 hard cases are related. The comparison used new permutations of known inputs, not a new distribution. No part of the argument requires each case to be an independent discovery. The graph identifiers in the analysis scripts select test inputs, never stored answers.

## Related work

- [Haythorpe, FHCP Challenge Set](https://arxiv.org/abs/1902.10352) describes the historical competition and graph families.
- [Haythorpe and Johnson, Change Ringing and Hamiltonian Cycles](https://arxiv.org/abs/1702.02623) describe the Stedman construction, in-out gadgets and difficult competition instances. [Johnson](https://easychair.org/publications/preprint/pp38) also gives a SAT encoding for the ringing problem.
- [Ohashi et al., SAT 2025](https://doi.org/10.4230/LIPIcs.SAT.2025.24) study cut-set feedback in SAT-based CEGAR. [StructHCP](https://arxiv.org/abs/2610.14780) studies structure-dependent representation selection.
- Cycle joining has precedents in other graph families, including [Sparse Kneser graphs are Hamiltonian](https://arxiv.org/abs/1711.01636).
