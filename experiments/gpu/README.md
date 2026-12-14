# Parallel period orientation

> Historical C++ experiment. Use the [matching source tree](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8) for the commands and timings below.

This prototype benchmarks the orientation step of the historical C++ periodic search. The [current Python results](../../README.md#full-set-results-by-version) come from separate full-set runs. See the [reproduction guide](../../docs/reproduction.md#five-process-replay) for those commands and timings.

## Rule

First enumerate short candidate orbits. For lengths 10 and 14 the GPU kernel grows paths from both ends, matches them in the middle and includes early closures with a dividing period. The host checks that a route never repeats a vertex or requires contradictory orientations of one switch.

Next pin the first ten binary orientation choices in all 1,024 ways. A CUDA block carries 32 assignments, one per bit. A candidate orbit survives in a lane only when every orientation it needs is still allowed in that lane. For a direction to survive, all three tails of its switch must have supporting orbits for both exponents. The two kernels are in [halves.cu](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/experiments/gpu/halves.cu). The [CPU implementation](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/experiments/gpu/support.hpp) applies the same rule.

A round can only remove choices. Any assignment satisfying the orientation constraints retains its own supporting orbits. This propagation need not resolve every choice. The implementation checks that the resulting P cycles have length ten and that applying B fourteen times returns to the starting point. It falls back to the Boolean solver if propagation does not yield an accepted assignment. Search over periodic groups and the final reconstruction still run on the CPU. A final tour is always validated against the input graph.

## Results

Graph 960, 24 runs per variant with a rotating order. Median elapsed time in milliseconds. Orientation includes candidate generation, data transfers, constraint processing and the Boolean orientation search when used. The whole-graph clock starts with a graph in memory. The one-time GPU initialization and compilation costs are excluded.

| Mode | Orientation algorithm | Orientation | Whole graph |
|---|---|---:|---:|
| 0 | Original enumeration and Boolean solver | 42.75 | 64.89 |
| 3 | GPU bidirectional enumeration and Boolean solver | 15.75 | 37.20 |
| 6 | Bit-parallel propagation, one CPU thread | 8.20 | 27.74 |
| 4 | Bit-parallel propagation, five CPU threads | 3.45 | 23.12 |
| 5 | Bit-parallel propagation, GTX 1060 | 2.52 | 22.26 |

The GPU variant beat the original in 24 of 24 pairs and the five-thread variant in 13 of 24. The largest gain came from reformulating the computation. The whole-graph comparison against five threads is close. One-time setup in the repeated run took about 484 ms for the existing CUDA context and code, plus 215 ms for the additional module.

All 17 graphs produced valid tours in both modes 0 and 5. One pass in each mode took 19.50 and 18.56 seconds respectively. Eight graphs reached the new propagation rule. Nine used the separate transit branch. A second GPU run with VERIFY_DOMAIN enabled compared all propagated domain words with the CPU on the eight applicable graphs. All matched. These trials do not establish a reliable speedup on the whole challenge set.

[Repeated runs](repeat.csv) | [17-graph comparison](all.csv) | [Domain cross-check](crosscheck.csv) | [Run instructions](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/docs/reproduction.md)

In modes 4, 5 and 6, enum_ms includes propagation on success. Use enum_ms plus after_enum_ms to compare the orientation stage across modes. Propagated is one when that stage succeeded without Boolean fallback. The program is a bounded prototype for the tested transition systems, with fixed capacities for 1,800 traversal vertices and 500,000 candidate keys. Full-set use is untested.
