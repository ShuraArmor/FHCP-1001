"""Pack FHCP inputs, run the C++ solver, and verify its one-based JSONL output."""

import argparse
import json
from math import isfinite
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parent
if not __package__:
    sys.path.insert(0, str(ROOT.parent))
from tools.verify_python import verify  # noqa: E402


def pack(graph, stream):
    text = graph.read_text()
    n = int(re.search(r"DIMENSION\s*:\s*(\d+)", text)[1])
    numbers = text.split("EDGE_DATA_SECTION", 1)[1].split("-1", 1)[0].split()
    values = [int(v) - 1 for v in numbers]
    if n < 3 or len(values) % 2 or any(v < 0 or v >= n for v in values):
        raise ValueError(f"Invalid graph {graph}")
    stream.write(struct.pack(f"<{2 + len(values)}i", n, len(values) // 2, *values))


def decode_record(line, name, position):
    """Read the seven header fields, period triples and zero-based tour from complete.cpp."""
    fields = line.split()
    if len(fields) < 7 or int(fields[0]) != position:
        raise ValueError(f"{name}: missing header or unexpected graph position")
    _, branch, ms, attempts, count, _imports, _work, *tail = fields
    seconds = float(ms) / 1000
    attempts, count = int(attempts), int(count)
    if not isfinite(seconds) or seconds < 0 or not 1 <= attempts <= 3:
        raise ValueError(f"{name}: invalid time or attempt count")
    offset = 3 * count
    # Periods describe restored pieces of a successful attempt, never an unknown.
    if count < 0 or (count and offset >= len(tail)):
        raise ValueError(f"{name}: incomplete period record")
    periods = []
    for j in range(0, offset, 3):
        regions, length, ret = map(int, tail[j : j + 3])
        if not (1 <= regions <= 300 and 1 <= length <= 16 and 1 <= ret <= 16):
            raise ValueError(f"{name}: period outside the discovery limits")
        periods.append(dict(regions=regions, p_length=length, b_return=ret, restored=True))
    cycle = [int(v) + 1 for v in tail[offset:]]
    row = dict(
        file=name,
        device="cuda",
        branch=branch,
        attempts=attempts,
        seconds=seconds,
        status="solved" if cycle else "unknown",
        cycle=cycle or None,
    )
    if periods:
        row["periods"] = periods
    return row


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
                row = decode_record(line, name, pos)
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
