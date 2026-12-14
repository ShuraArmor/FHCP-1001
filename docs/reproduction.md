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
python tools/verify_python.py D:\FHCP results/python.jsonl.xz
python -m unittest discover -s tests
~~~

A file path solves a single graph. A directory processes all .hcp files unless `--ids` selects a subset. Output contains one JSON record per graph. A cycle lists one-based vertices once, with the closing edge implicit. The Python API uses zero-based indices. An unknown result means search ended without a witness. The CLI exits with status 1 if any graph remains unknown.

`--scramble SEED` permutes input order, vertex names, edge order and endpoint orientation. `--canonical` then normalizes vertex and edge order with igraph. Both maps are inverted before validation. The verifier independently reads the original graph files. It rejects duplicate records, missing graphs, repeated vertices, invalid edges and missing closure.

## Recorded Python runs

The [full run](../results/python.csv) used five independent processes sharing one GPU. Each process received graph IDs in descending order with the same remainder modulo five. Each graph was submitted once with a 90-second soft deadline. The reported times include preprocessing, JIT work inside the solve, search, transfers and reconstruction. They exclude file I/O, engine construction and final verification. Timing checks occur between operations, so this is a soft limit. Simultaneous runs contend for the same hardware. The sum of these times is not wall time.

The [17-graph check](../results/python-scrambled17.csv) used a new virtual environment, one process and the following commands. The 17 IDs select a test set only. The solver receives only the graph.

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
| [courses](../fhcp/courses.py), [period_gpu](../fhcp/period_gpu.py) | Detect periods 10 and 14, propagate orientation support and merge cycles |
| [switches](../fhcp/switches.py) | Contract squares, coordinate districts and restore a connected cycle |
| [search](../fhcp/search.py) | Enforce degrees with PySAT and learn connectivity constraints from disconnected covers |

The port preserves the target and structural rules. The older engine ran several cooperating C++ searches with custom branching and propagation. Python calls PySAT for Boolean search and adds connectivity constraints between models. Python also propagates forced predecessors and successors before tracing regional choices. Equal boundary states may keep different witnesses on a GPU. Search order, deadlines, cycles and speed can therefore differ. Bounded tables and search budgets make this a witness finder. Failure does not prove that a graph is non-Hamiltonian.

## Historical C++ release

The [source snapshot](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8) contains the [build and replay instructions](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/docs/reproduction.md), older stress tests and CUDA prototype. Run `python tools/verify.py D:\FHCP` to verify the six original logs, the reconstructed inputs and the study data using only the standard library.

The current tree contains Python code and evidence. The native sources and build scripts are archived separately. The original [frozen manifest](../evidence/priority/frozen.sha256) is unchanged. To also verify the 33 historical source and build files in that manifest, append `--archive D:\native-archive` to the verification command. The directory must contain the original evidence folder from [622d805](https://github.com/ShuraArmor/FHCP-1001/tree/622d805/evidence). The checker reports whether the sources were checked. The original executable was never distributed. If supplied in the external snapshot it is also checked.
