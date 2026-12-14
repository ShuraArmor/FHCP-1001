"""Replay the five-process FHCP CUDA protocol and retain all worker logs."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]


def partitions():
    return [[i for i in range(1001, 0, -1) if i % 5 == j] for j in range(5)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphs", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New directory for this run")
    parser.add_argument(
        "--scramble", type=int, help="Shuffle each batch and canonicalize each graph"
    )
    args = parser.parse_args()
    graphs, out = args.graphs.resolve(), args.out.resolve()
    batches = partitions()
    for batch in batches:
        for i in batch:
            path = graphs / f"graph{i}.hcp"
            if not path.is_file():
                parser.error(f"Missing {path}")
    if out.exists():
        parser.error(f"Choose a new output directory. Existing results at {out} will be preserved.")
    out.mkdir(parents=True)
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", NUMBA_CUDA_LOW_OCCUPANCY_WARNINGS="0")
    extra = [] if args.scramble is None else ["--scramble", str(args.scramble), "--canonical"]
    logs = [out / f"worker-{j}.jsonl" for j in range(len(batches))]
    workers = []
    start = perf_counter()
    try:
        for j, batch in enumerate(batches):
            cmd = [
                sys.executable,
                "-X",
                "faulthandler",
                "-m",
                "fhcp",
                str(graphs),
                "--device",
                "cuda",
                "--seconds",
                "90",
                "--out",
                str(logs[j]),
                *extra,
                "--ids",
                *map(str, batch),
            ]
            with logs[j].with_suffix(".log").open("wb") as stream:
                workers.append(
                    subprocess.Popen(
                        cmd, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT
                    )
                )
        codes = [worker.wait() for worker in workers]
    finally:
        for worker in workers:
            if worker.poll() is None:
                worker.terminate()
                worker.wait()
    elapsed = perf_counter() - start
    run = dict(
        workers=len(workers),
        device="cuda",
        soft_limit_seconds=90,
        scramble=args.scramble,
        canonical=bool(extra),
        worker_exit_codes=codes,
        worker_wall_seconds=elapsed,
        python=sys.version,
    )
    (out / "run.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf8", newline="\n")
    print(f"Worker wall time {elapsed:.3f}s. Logs saved in {out}", flush=True)
    # Audit partial output too, but never score an incomplete batch as a success.
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools/verify_python.py"),
            str(graphs),
            *map(str, logs),
            "--fhcp",
            *(["--allow-incomplete"] if any(codes) else []),
            "--csv",
            str(out / "verified.csv"),
        ],
        check=True,
    )
    if any(codes):
        raise SystemExit(f"Unsolved graphs or worker failure. Exit codes {codes}. See worker logs.")


if __name__ == "__main__":
    main()
