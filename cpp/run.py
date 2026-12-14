"""Pack FHCP inputs, run the C++ solver, and verify its one-based JSONL output."""

import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "tools"))
from verify_python import verify  # noqa: E402


def pack(graph, stream):
    text = graph.read_text()
    n = int(re.search(r"DIMENSION\s*:\s*(\d+)", text)[1])
    numbers = text.split("EDGE_DATA_SECTION", 1)[1].split("-1", 1)[0].split()
    values = [int(v) - 1 for v in numbers]
    if n < 3 or len(values) % 2 or any(v < 0 or v >= n for v in values):
        raise ValueError(f"Invalid graph {graph}")
    stream.write(struct.pack(f"<{2 + len(values)}i", n, len(values) // 2, *values))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphs", type=Path)
    parser.add_argument("--ids", nargs="+", type=int)
    parser.add_argument("--out", required=True, type=Path, help="New JSONL file")
    args = parser.parse_args()
    files = [f"graph{i}.hcp" for i in args.ids or range(1, 1002)]
    if len(files) != len(set(files)):
        parser.error("Duplicate graph IDs")
    if args.out.suffix != ".jsonl":
        parser.error("Use a .jsonl output filename")
    if args.out.exists() or args.out.with_suffix(".json").exists():
        parser.error("Choose a new output file")
    exe = ROOT / "build" / "complete.exe"
    if not exe.is_file():
        parser.error("Run cpp/build.ps1 first")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        binary = Path(tmp) / "graphs.bin"
        log = Path(tmp) / "native.txt"
        with binary.open("wb") as stream:
            for name in files:
                pack(args.graphs / name, stream)
        # The three NVRTC kernel files are read relative to the process directory.
        start = perf_counter()
        with log.open("wb") as stream:
            subprocess.run(
                [exe, binary],
                cwd=ROOT / "src",
                stdout=stream,
                check=True,
                env=dict(os.environ, OMP_WAIT_POLICY="PASSIVE"),
            )
        wall = perf_counter() - start
        print(f"Native process wall time: {wall:.3f} s", flush=True)
        with log.open() as lines, args.out.open("x", encoding="utf8") as out:
            for pos, (name, line) in enumerate(zip(files, lines, strict=True), 1):
                number, branch, ms, attempts, count, _, _, *tail = line.split()
                offset = 3 * int(count)
                if offset < 0 or offset > len(tail):
                    raise ValueError(f"Invalid period record for {name}")
                path = tail[offset:]
                if int(number) != pos:
                    raise ValueError(f"Unexpected graph position {number}")
                row = dict(
                    file=name,
                    device="cuda",
                    branch=branch,
                    attempts=int(attempts),
                    seconds=float(ms) / 1000,
                    status="solved" if path else "unknown",
                    cycle=[int(v) + 1 for v in path] or None,
                )
                if offset:
                    row["periods"] = [
                        dict(
                            regions=int(tail[j]),
                            p_length=int(tail[j + 1]),
                            b_return=int(tail[j + 2]),
                            restored=True,
                        )
                        for j in range(0, offset, 3)
                    ]
                print(json.dumps(row, separators=(",", ":")), file=out)
    rows = verify(args.graphs, [args.out], set(files), allow_incomplete=True)
    hits = sum(r["status"] == "solved" for r in rows.values())
    print(f"{hits}/{len(files)} verified")
    metadata = dict(
        device="cuda",
        workers=1,
        native_process_wall_seconds=wall,
        source="cpp/src",
        omp_wait_policy="PASSIVE",
        input="original" if args.ids is None else args.ids,
        verified=hits,
    )
    with args.out.with_suffix(".json").open("x", encoding="utf8", newline="\n") as f:
        json.dump(metadata, f, indent=2)
        f.write("\n")
    return int(hits != len(files))


if __name__ == "__main__":
    sys.exit(main())
