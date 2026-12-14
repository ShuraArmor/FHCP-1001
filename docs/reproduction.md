# Reproduction

## Check the archive

Use Python 3.11+ with assertions enabled and the original graph files in numerical order, retaining the original edge order. All paths below start at repository root. Replace the example path with the location of graph1.hcp through graph1001.hcp. A working Python verifier does not require CUDA.

~~~powershell
$G = 'D:\FHCP'
python tools/verify.py $G
~~~

This reads the two compressed full-run logs in results, compares the input hashes, timings, attempts and branch labels with the full-set archive, then checks each closed tour. It also validates all experimental GPU runs and the archived policy comparison, including controls and reduced certificates, in a temporary directory. It checks supplied transition tables. Regenerating tables from graphs is a separate step below.

The six .xz files in results encode the original tour logs losslessly. After XZ decompression each file begins with the SHA-256 digest of the raw log, followed by record headers including the starting vertex. At each fork, the next byte gives the zero-based rank among unvisited neighbors sorted by original vertex label. Rank 255 is an escape followed by four little-endian bytes. Forced moves cost no bytes. The decoder restores any external relabeling and checks each digest. It does not call the solver. To export the six raw logs permanently, use a fresh output directory.

~~~powershell
python tools/tours.py $G out/restored
~~~

Each raw complete log line has eight fields followed by the zero-based tour. The fields are graph number, branch, milliseconds, attempts, two reserved fields, imported conflicts and a branch-specific work counter. The closing edge is implicit. The complete_perm log uses externally permuted vertex labels. The verifier reverses that permutation. The two orbit columns in results/all_runs.csv come from earlier single-attempt experiments. Only the two complete runs have full-set witnesses here.

## Build and run

For the current solver, see the [canonical input mode and regression tests](isomorphism.md#reproduce). The commands below use raw inputs by default. To reproduce the original implementation, check out [v1.0.0](https://github.com/ShuraArmor/FHCP-1001/tree/v1.0.0) in a separate directory.

The recorded builds used Windows, MinGW-w64 g++ 13.2 with OpenMP and NVIDIA CUDA 11.8 with NVRTC, targeting compute_61 on a GTX 1060 6 GB. Current toolkits or architectures may require adapting the target. Ensure nvcc, g++ and the CUDA runtime libraries are available. Run the following commands from PowerShell. Each target writes to a new directory under out. Use --out with a fresh path to repeat.

~~~powershell
Push-Location src
.\build_complete.ps1
Pop-Location
python tools/run.py $G original
python tools/run.py $G permuted

.\experiments\gpu\build.ps1
python tools/run.py $G gpu
~~~

The wrapper sets OMP_WAIT_POLICY to PASSIVE, writes fresh inputs from the graph directory, runs the appropriate executable, and checks returned tours. The complete solver can retry using a deterministic relabeling after a miss. It uses an internal soft target of five seconds per attempt and scores the whole graph against fifteen seconds. The archived original order run used one attempt on every graph. Timings and even success can vary with hardware and thread scheduling. The GPU experiment has its own copy of the instrumented solver and uses a single attempt.

## Additional experiments

Work in a disposable copy of the repository for these commands. Re-running them overwrites the archived experiment logs in that copy. The evidence folder keeps the original relative layout and a second copy of the timing table to preserve the frozen experiment digests. The recorded binary is omitted. The evidence/priority folder name identifies the experiment directory and is not a claim of priority.

~~~powershell
Push-Location evidence/priority
.\run.ps1 -Graphs $G
python verify_pair.py $G
g++ -std=c++17 -O3 -fopenmp certificate.cpp -o certificate.exe
.\certificate.exe $G
python verify_certificate.py
Pop-Location

Push-Location evidence/core17
g++ -std=c++17 -O3 -fopenmp shapes.cpp -o shapes.exe
.\shapes.exe $G | Set-Content -Encoding ascii shapes.csv
g++ -std=c++17 -O3 match.cpp -o match.exe
.\match.exe
python verify.py
Pop-Location
~~~

The external programs are not included. In evidence/priority the hcup_run.py and portfolio.py scripts take paths to the HCup executable and the graph directory on Linux. The local HCup build linked CaDiCaL d0b4cdea15b63dd23b37aa825339ca3edeba45d6. The HCup checkout commit is unknown. Source and binary fingerprints are in external.sha256. The lkh_run.py script takes paths to the timed LKH executable and the graph directory on Windows. The timing hook in compile_lkh.py assumes vendor/LKH-2.0.12/SRC is present in its working directory.
