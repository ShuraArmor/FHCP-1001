# Solving the same graph under different labels

> Historical C++ experiment. Use the [matching source tree](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8) for the commands and timings below.

The [v1.0.0 stress test](../archive/evidence/audit/scrambled.csv) verified 997 of 1,001 cycles within 15 seconds each. It changed graph order, vertex IDs, edge order and endpoint order. Those changes preserve every undirected graph. A [separate replay](../archive/evidence/audit/replay.csv) of the four misses succeeded without changing their edges. That gave us two things to check independently. Did the solver see the same structure? Did it have time to finish its search?

## Changes to the solver

**Preserve progress on regional choices.** On the four previously missed graphs, a diagnostic replay of the old regional search reduced each to the same 84-region transition problem and found a solution after 13,209 conflicts each. The [old engine](https://github.com/ShuraArmor/FHCP-1001/blob/v1.0.0/src/orbit.hpp) could discard that search after 1.35 seconds. Relabeling and retrying could lead right back to the same search with the same seed. Individual conflict counts at the time of the historical timeouts were not recorded.

The [new engine](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/orbit.hpp) lets that search run up to the existing attempt deadline, reserving 50 ms. A later attempt uses a different search seed. The [regional ordering](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/canon.hpp) considers every tied anchor that yields a discrete coloring, in both directions, within the existing 12-anchor limit. The solver still has at most three attempts, a five-second target per attempt and a 15-second scoring threshold per graph.

**Keep the square structure when districts fail.** During development, graph 948 timed out with the regional change and full input normalization. Its large piece has 984 four-vertex squares. Previously, when district decomposition failed, the solver fell back to searching individual edges. The [new routine](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/districts.hpp) first tries to connect the contracted squares as one network. It searches over which external wires to use. Whenever a candidate leaves a component isolated, the next candidate must use at least one wire across that cut. Once connected, the [expansion step](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/src/switches.hpp) can change the pairing inside a square to join loops. This uses up to 1.25 seconds **inside** the attempt budget. The generic search remains available. The rule checks structural conditions only.

## Normalizing the whole graph

Use `--canonical` to run [BLISS through python-igraph 1.0.0](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/tools/canonical.py) on every simple undirected input. The wrapper orders the vertices canonically, sorts the undirected edges and records a SHA-256 digest of the resulting binary graph. The solver sees only the normalized graph. After solving, the wrapper maps the cycle back to the incoming labels. The independent checker then undoes the test permutation and checks all vertices and edges, including closure, on the original graph.

In the same machine tests, a matching digest tells us that the solver received the same graph encoding in these runs. Wall-clock deadlines, parallel scheduling and conflict sharing can still change the search. Several different cycles can be valid on the same graph. The raw C++ executable includes both search improvements. Full input normalization is a separate option in the Python wrappers.

## Results on the development machine

| Input | Verified within 15 s | Sum | Slowest | Canonical inputs matching original |
|:---|---:|---:|---:|---:|
| [Original](../archive/evidence/isomorphism/original/report.csv) | 1,001 / 1,001 | 128.42 s | 2.507 s | [Reference](../archive/evidence/isomorphism/original/canonical.csv) |
| [Historical permutation](../archive/evidence/isomorphism/history/report.csv) | 1,001 / 1,001 | 117.08 s | 3.039 s | [1,001 / 1,001](../archive/evidence/isomorphism/history/canonical.csv) |
| [New permutation, seed 20261214](../archive/evidence/isomorphism/fresh/report.csv) | 1,001 / 1,001 | 121.87 s | 7.002 s | [1,001 / 1,001](../archive/evidence/isomorphism/fresh/canonical.csv) |
| [Historical permutation, raw C++ input](../archive/evidence/isomorphism/native/report.csv) | 1,001 / 1,001 | 84.75 s | 2.588 s | Normalization off |

All times in the table sum per-graph measurements or give the maximum over them. Totals include normalization and mapping back when enabled, all search attempts and device work. File I/O, generating test permutations, one-time setup and separate verification are excluded. Runs shared the development machine with other work. The comparison of interest is verified coverage, input equality and maximum time under the fixed scoring rule.

For seed `3651876939008592220`, the SHA-256 of the complete input stream in both the [raw run](../archive/evidence/isomorphism/native/run.txt) and the [run before normalization](../archive/evidence/isomorphism/history/run.txt) matches the [original stress test](../archive/evidence/audit/scrambled.txt). The raw run solved all 1,001 graphs on the first attempt. The numbers below include normalization and inverse mapping. All four earlier misses passed on the first attempt in this new full-set run.

| Graph | Old stress test | New run with normalization |
|---:|---:|---:|
| 974 | timeout | 1.047 s |
| 668 | timeout | 0.740 s |
| 971 | timeout | 0.747 s |
| 710 | timeout | 0.762 s |
| 948 | 4.021 s | 0.238 s |

A [separate regression](../archive/evidence/isomorphism/relabel.csv) ran these five graphs with seeds 1 through 10. All **50/50** returned verified cycles on the first attempt. The maximum was 2.269 seconds including normalization and inverse mapping. These are 50 permutations of five known graphs.

## Reproduce

Start at the repository root with the [documented build tools](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/docs/reproduction.md#build-and-run) and the original graph directory in `$G`. The optional Python dependency is pinned to fix the permutation convention. Use a fresh output directory for every run.

~~~powershell
python -m venv out/iso-env
$py = '.\out\iso-env\Scripts\python.exe'
& $py -m pip install igraph==1.0.0
Push-Location src
.\build_complete.ps1
Pop-Location
& $py -m unittest discover -s tests
& $py tools/run.py $G original --canonical --out out/base
& $py tools/blind_run.py $G --canonical --seed 3651876939008592220 --out out/history
& $py tools/blind_run.py $G --canonical --seed 20261214 --out out/fresh
& $py tests/compare_runs.py out/base/original out/history out/fresh
& $py tests/relabel.py $G --out out/relabel
& $py tools/blind_run.py $G --seed 3651876939008592220 --out out/native
~~~

[Unit tests](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/tests/test_canonical.py) enumerate all 720 labelings of each of two six-vertex graphs, including a symmetric cycle, and vary edge order and endpoint direction. [The full-set check](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/tests/compare_runs.py) aligns the 1,001 digests by original graph ID, checks timing arithmetic and rejects any incomplete run. The verifier for the historical release still uses the Python standard library alone.
