# Running FHCP-1001 in Python

Use 64-bit CPython 3.12. Download the [FHCP Challenge Set](https://sites.flinders.edu.au/flinders-hamiltonian-cycle-project/fhcp-challenge-set/) and extract the directory containing graph1.hcp through graph1001.hcp. Run these commands in the repository root. Replace D:\FHCP with that directory.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-cuda.txt
python -m fhcp D:\FHCP --ids 1 385 960 --device cuda --out sample.jsonl
python tools/verify_python.py D:\FHCP sample.jsonl --ids 1 385 960
~~~

For CPU use `requirements.txt` and `--device cpu`. The CUDA configuration was tested on Windows with a GeForce GTX 1060 6 GB, CUDA Toolkit 11.8 on PATH and an NVIDIA driver. Numba compiles kernels at first use. PySAT and Numba use native libraries. No repository C++ build or custom extension is required. Explicit CUDA mode requires an available GPU. Automatic selection uses the CPU when CUDA is unavailable.

## Solve and verify

~~~powershell
python -m fhcp D:\FHCP --device cuda --seconds 90 --out run.jsonl
python tools/verify_python.py D:\FHCP run.jsonl
python tools/verify_python.py D:\FHCP results/frontier-original.jsonl.xz --fhcp --check-archive --csv verified.csv
python tools/verify_python.py D:\FHCP results/frontier-shuffled.jsonl.xz --fhcp --check-archive
python -m unittest discover -s tests
~~~

A file path solves a single graph. A directory processes all .hcp files unless `--ids` selects a subset. Output contains one JSON record per graph. A cycle lists one-based vertices once, with the closing edge implicit. The Python API uses zero-based indices. An unknown result means search ended without a witness. The CLI exits with status 1 if any graph remains unknown.

`--scramble SEED` permutes input order, vertex names, edge order and endpoint orientation. `--canonical` then normalizes vertex and edge order with igraph. Both maps are inverted before validation. The verifier independently reads the original graph files. It rejects duplicate records, missing graphs, repeated vertices, invalid edges and missing closure.

## Five-process replay

From the repository root, choose a different output directory for each run. The single-process command above uses a different schedule.

~~~powershell
python tools/benchmark.py D:\FHCP --out out/original
python tools/benchmark.py D:\FHCP --out out/shuffled --scramble 20261214
~~~

The script starts five CUDA processes with OpenBLAS limited to one thread per process. Each worker takes one residue class modulo five, in descending graph ID order. The shuffled command also shuffles each worker's list, permutes each input and enables canonicalization. The worker budget is 90 seconds per graph. A new output directory contains worker JSONL files, console logs, run metadata and a CSV after verification. An unknown result or a failed worker makes the benchmark exit nonzero. Inspect the logs before retrying. A new run always starts from scratch.

The **worker wall time** in `run.json` runs from launching workers through waiting for the last exit. It includes startup, input and output, and the CLI's own tour checks. The separate archive verification happens afterward. The **per-graph solver time** excludes file I/O, solver construction, input scrambling, undoing the test permutation and the final tour check. It includes canonicalization and its inverse when enabled. A soft deadline can be exceeded between checks.

| Run | Verified / unknown / missing | Worker wall time | Logged cycles |
|---|---:|---:|---|
| [Current original order](../results/frontier-original.json) | 1,001 / 0 / 0 | 314.77 s | [JSONL](../results/frontier-original.jsonl.xz) |
| [Current shuffled and canonicalized](../results/frontier-shuffled.json) | 1,001 / 0 / 0 | 301.69 s | [JSONL](../results/frontier-shuffled.jsonl.xz) |
| [Earlier original-order repeat](../results/replay.json) | 1,001 / 0 / 0 | 241.98 s | [JSONL](../results/replay.jsonl.xz) |
| [Before the fix, interrupted](../results/shuffled-1.json) | 945 / 3 / 53 | 301.92 s | [JSONL](../results/shuffled-1.jsonl.xz) |
| [Before the fix, full rerun](../results/shuffled-2.json) | 998 / 3 / 0 | 386.14 s | [JSONL](../results/shuffled-2.jsonl.xz) |

### Rechecking a narrow frontier after splitting

The two current runs use the same worker assignments, graph order and options as the corresponding earlier runs. All five workers in each run exited successfully. For each shuffled input, the CLI reverses canonicalization and the test permutation before storing the tour. The verification commands above check every stored edge on the original graph.

The earlier solver tried a linear ordering on the whole graph. Below a two-edge cut it switched directly to region elimination or Boolean search. On graphs 662, 835 and 978 the expensive step was in a component of 829 vertices. These components have different edges. A narrow linear order exists for each even though the whole graph failed that test.

The [solver](../fhcp/solver.py) now also calls [sequence](../fhcp/plans.py) on cut components with vertices that have no forced edge. This tests the given order, a breadth-first order and its reverse. If the order fits the 14-slot frontier, the existing CPU or CUDA routine tracks at most 1,024 states per step. A virtual vertex has degree two, so a valid local cycle must use both edges of the virtual return. We keep only the real edge IDs when joining the pieces. Invalid or missing local tours fall through to the existing alternatives. Graph IDs, component sizes and archived cycles play no role in this dispatch.

The [regression test](../tests/test_solver.py) builds two prisms joined by a two-edge cut. It exercises the same reconstruction on original, relabeled and canonicalized inputs and checks fallback on an invalid candidate. The benchmark remains a bounded search. Passing this permutation does not guarantee a solve on every ordering or hardware configuration.

### Three graphs without canonicalization

As an additional check, we disabled canonicalization on the three previously timed-out cases. Each seed used a new CUDA process with the same soft limit. All nine cycles passed independent verification. The commands below reproduce the check and validate the archived tours.

~~~powershell
foreach ($seed in 1,2,3) {
    python -m fhcp D:\FHCP --device cuda --seconds 90 --ids 662 835 978 --scramble $seed --out "raw-$seed.jsonl"
    python tools/verify_python.py D:\FHCP "raw-$seed.jsonl" --ids 662 835 978
    python tools/verify_python.py D:\FHCP "results/frontier-raw-$seed.jsonl.xz" --ids 662 835 978
}
~~~

These are three-graph checks only. The full shuffled benchmark uses canonicalization.

### Earlier runs

Both earlier shuffled runs reached the soft deadline on graphs 662, 835 and 978. In the first run, worker 0 exited with Windows status 3221225477 during a PySAT MiniSat call after writing 147 records. Graph 485 was next in the sequence and solved separately. Its isolated result is excluded. The cause of the interruption remains unresolved. Both earlier stress archives retain every emitted record. The verifier's partial-run reporting was added after these workers launched and was applied to their saved logs.

~~~powershell
python tools/verify_python.py D:\FHCP results/replay.jsonl.xz --fhcp --check-archive
python tools/verify_python.py D:\FHCP results/shuffled-1.jsonl.xz --fhcp --allow-incomplete
python tools/verify_python.py D:\FHCP results/shuffled-2.jsonl.xz --fhcp --allow-incomplete
~~~

Strict verification requires one valid tour per requested graph. `--allow-incomplete` separately reports missing rows and explicit unknowns with a null cycle. It checks every claimed tour and computes timing statistics for solved graphs only. Duplicate IDs, duplicate records and invalid timing values are rejected in both modes. Use a new filename for `--csv`.

`--fhcp` compares the full ordered graph stream with [the original input digest](../results/input_hash.txt). `--check-archive` compares the bundled Python results to [the checksum list](../results/python.sha256). These checks detect file changes relative to the recorded digests. The verifier reads recorded times and cannot independently establish how long the original process ran.

## Automatic period discovery

For a network with six local paths per region, the solver checks whether the allowed transitions form alternating six-cycles. Each such cycle gives a choice between two orientations. One choice defines the successors for P. Its complement defines the successors for B.

1. Find the shortest length for which every P orbit can have that exact length.
2. Keep the length and reconsider all orientations jointly for P and B. Try return times in ascending order. A return time of 14, for example, allows B orbits of lengths 1, 2, 7 and 14. Check that their least common multiple is 14.
3. Use the resulting orbits to build one tour. The independent verifier checks the reconstructed tour against the original input.

The search considers up to 300 regions, lengths and return times from 1 through 16, and up to 65,536 candidate walks per length. It considers only the shortest feasible P length. The CPU enumerates walks with prefix pruning. CUDA joins two half walks and propagates compatible orientations in parallel. SAT checks feasibility for P and resolves remaining choices. If the solver finds no usable plan, it can try other methods within the remaining time.

The optional `periods` field records each plan's region count, `p_length`, `b_return` and whether the corresponding subgraph was restored. The CSV stores this list as JSON. The verifier checks the tour. To check the discovery rule independently, [the tests](../tests/test_periods.py) exhaust all orientations on small synthetic networks, including one with a 21-step return outside the bound.

## Recorded Python runs

The current [original-order run](../results/frontier-original.csv), the [previously published automatic-period run](../results/auto-periods.csv) and the [earlier fixed-period run](../results/python.csv) each used five independent processes sharing one GPU. Each process received graph IDs in descending order with the same remainder modulo five. Each graph was submitted once with a 90-second soft deadline. The reported times include preprocessing, JIT work inside the solve, search, transfers and reconstruction. They exclude file I/O, engine construction and final verification. Timing checks occur between operations, so this is a soft limit. Simultaneous runs contend for the same hardware. The sum of these times is not wall time.

In the previously published automatic-period run, the 18 networks solved with period discovery had 70 regions (10 graphs), 140 regions (7 graphs) or 210 regions (1 graph). All returned the same pair. An earlier attempt stopped in one worker without a diagnostic. That worker's 201 graphs passed on retry. The archive contains a fresh five-process run from start to finish.

## Checking the 18 periodic cases

The [current original](../results/frontier-original.csv) and [shuffled](../results/frontier-shuffled.csv) CUDA runs both recorded (10, 14) for the same 18 graphs. The earlier [CPU](../results/auto-cpu18.jsonl.xz) and [shuffled CUDA](../results/auto-shuffled18.jsonl.xz) subset archives agree on the graph IDs and period pairs. Those subset timings predate the change to component solving.

An earlier SAT schedule timed out on shuffled graph 761 after restoring its periodic component. The remaining component had 829 vertices. The solver now tries a narrow frontier on eligible pieces before SAT. For degree-four components that reach SAT, it gives MiniSat at most five seconds or half the remaining budget, whichever is shorter, then tries CaDiCaL if needed.

The commands select the 18 graphs from the current full run and verify the newly generated tours. The final two commands verify the older subset archives.

~~~powershell
$ids = Import-Csv results/frontier-original.csv |
    Where-Object periods |
    ForEach-Object { [int]($_.file.Substring(5).Split('.')[0]) } |
    Sort-Object -Descending
python -m fhcp D:\FHCP --device cpu --ids $ids --out cpu.jsonl
python -m fhcp D:\FHCP --device cuda --ids $ids --scramble 20261214 --canonical --out shuffled.jsonl
python tools/verify_python.py D:\FHCP cpu.jsonl --ids $ids
python tools/verify_python.py D:\FHCP shuffled.jsonl --ids $ids
python tools/verify_python.py D:\FHCP results/auto-cpu18.jsonl.xz --ids $ids
python tools/verify_python.py D:\FHCP results/auto-shuffled18.jsonl.xz --ids $ids
~~~

## Historical Python checks

The earlier fixed-period [17-graph check](../results/python-scrambled17.csv) used a new virtual environment, one process and the following commands. The 17 IDs select a test set only. The solver receives only the graph.

~~~powershell
$ids = (Import-Csv evidence/StructHCP-table5-17.csv).graph
python -m fhcp D:\FHCP --device cuda --ids $ids --scramble 20261214 --canonical --out permuted.jsonl
python tools/verify_python.py D:\FHCP results/python-scrambled17.jsonl.xz --ids $ids
~~~

## Where the rules live

| Module | Responsibility |
|---|---|
| [graph](../fhcp/graph.py) | Propagate forced or excluded edges, split at two-edge cuts and trace a tour |
| [solver](../fhcp/solver.py) | Choose routines by structure and reassemble original edges |
| [plans](../fhcp/plans.py), [boundary](../fhcp/boundary.py), [gpu](../fhcp/gpu.py) | Schedule boundary joins and use the same transition functions on CPU and CUDA |
| [routes](../fhcp/routes.py), [canonical](../fhcp/canonical.py) | Enumerate local traversals, fold symmetries and reject isolated components |
| [periods](../fhcp/periods.py), [period_gpu](../fhcp/period_gpu.py), [courses](../fhcp/courses.py) | Discover compatible periods, propagate orientations and merge cycles |
| [switches](../fhcp/switches.py) | Contract squares, coordinate districts and restore a connected cycle |
| [search](../fhcp/search.py) | Enforce degrees with PySAT and learn connectivity constraints from disconnected covers |

The port preserves the target and structural rules. The older engine ran several cooperating C++ searches with custom branching and propagation. Python calls PySAT for Boolean search and adds connectivity constraints between models. Python also propagates forced predecessors and successors before tracing regional choices. Equal boundary states may keep different witnesses on a GPU. Search order, deadlines, cycles and speed can therefore differ. Bounded tables and search budgets make this a witness finder. Failure does not prove that a graph is non-Hamiltonian.

## Historical C++ release

The [source snapshot](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8) contains the [build and replay instructions](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/docs/reproduction.md), older stress tests and CUDA prototype. Run `python tools/verify.py D:\FHCP` to verify the six original logs, the reconstructed inputs and the study data using only the standard library.

The current tree contains Python code and evidence. The native sources and build scripts are archived separately. The original [frozen manifest](../evidence/priority/frozen.sha256) is unchanged. To also verify the 33 historical source and build files in that manifest, append `--archive D:\native-archive` to the verification command. The directory must contain the original evidence folder from [622d805](https://github.com/ShuraArmor/FHCP-1001/tree/622d805/evidence). The checker reports whether the sources were checked. The original executable was never distributed. If supplied in the external snapshot it is also checked.
