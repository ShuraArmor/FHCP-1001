"""Independent verifier for one-based FHCP JSONL witnesses, optionally XZ-compressed."""

import argparse
import csv
import hashlib
import json
import lzma
import math
from pathlib import Path
import re
from statistics import median
import struct
import sys

RESULTS = Path(__file__).resolve().parents[1] / "results"


def check_inputs(graphs):
    """Use the same zero-based, ordered edge stream as the C++ archive."""
    digest = hashlib.sha256()
    for i in range(1, 1002):
        text = (graphs / f"graph{i}.hcp").read_text()
        n = int(re.search(r"DIMENSION\s*:\s*(\d+)", text)[1])
        raw = text.split("EDGE_DATA_SECTION", 1)[1].split("-1", 1)[0].split()
        values = [int(x) - 1 for x in raw]
        digest.update(struct.pack(f"<{2 + len(values)}i", n, len(values) // 2, *values))
    expected = (RESULTS / "input_hash.txt").read_text().split()[0]
    if digest.hexdigest() != expected:
        raise ValueError("FHCP graph data or edge order differs from the recorded benchmark")


def check_archive():
    """Detect changes to the published Python logs and their CSV summaries."""
    for line in (RESULTS / "python.sha256").read_text().splitlines():
        expected, name = line.split()
        with (RESULTS / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Checksum mismatch for {name}")


def check(file, cycle):
    # Re-read the input directly. Do not share parsing, labels or edge tests
    # with the solver. Include the last-to-first edge in the check.
    text = file.read_text()
    n = int(re.search(r"DIMENSION\s*:\s*(\d+)", text)[1])
    if (
        not isinstance(cycle, list)
        or len(cycle) != n
        or any(type(v) is not int for v in cycle)
        or set(cycle) != set(range(1, n + 1))
    ):
        raise ValueError(f"{file.name}: invalid vertex sequence")
    raw = iter(map(int, text.split("EDGE_DATA_SECTION", 1)[1].split("-1", 1)[0].split()))
    edges = {tuple(sorted(pair)) for pair in zip(raw, raw, strict=True)}
    for a, b in zip(cycle, cycle[1:] + cycle[:1]):
        if (min(a, b), max(a, b)) not in edges:
            raise ValueError(f"{file.name}: missing edge {a}-{b}")


def verify(graphs, logs, expected, *, allow_incomplete=False):
    rows = {}
    for log in logs:
        opener = lzma.open if log.suffix == ".xz" else open
        with opener(log, "rt", encoding="utf8") as stream:
            for line in stream:
                row = json.loads(line)
                name = row["file"]
                if name in rows or name not in expected:
                    raise ValueError(f"Duplicate or unexpected graph {name}")
                seconds = row.get("seconds")
                if (
                    type(seconds) not in (int, float)
                    or seconds < 0
                    or seconds > sys.float_info.max
                    or not math.isfinite(seconds)
                ):
                    raise ValueError(f"{name}: expected a finite nonnegative time in seconds")
                cycle = row.pop("cycle")
                if row["status"] == "solved":
                    check(graphs / name, cycle)
                elif not (allow_incomplete and row["status"] == "unknown" and cycle is None):
                    raise ValueError(f"{name}: inconsistent status or no witness")
                rows[name] = row
    missing = expected - rows.keys()
    if missing and not allow_incomplete:
        raise ValueError(f"{len(missing)} missing, including {min(missing)}")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphs", type=Path)
    parser.add_argument("logs", type=Path, nargs="+")
    parser.add_argument("--ids", type=int, nargs="+", help="Default checks all 1001 IDs")
    parser.add_argument(
        "--csv", type=Path, help="Create a new CSV without replacing existing files"
    )
    parser.add_argument("--fhcp", action="store_true", help="Check the original full input digest")
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="Audit an interrupted run and report unknown and missing graphs separately",
    )
    parser.add_argument(
        "--check-archive", action="store_true", help="Check bundled Python result checksums"
    )
    args = parser.parse_args()
    if args.ids and len(set(args.ids)) != len(args.ids):
        parser.error("Duplicate graph IDs")
    if args.csv and args.csv.exists():
        parser.error(f"Output already exists: {args.csv}")
    if args.fhcp:
        check_inputs(args.graphs)
        print("FHCP input digest matches.")
    if args.check_archive:
        check_archive()
        print("Bundled Python archive checksums match.")
    names = [f"graph{i}.hcp" for i in args.ids or range(1, 1002)]
    rows = verify(args.graphs, args.logs, set(names), allow_incomplete=args.allow_incomplete)
    if not rows:
        parser.error("No records to verify")
    if args.csv:
        with args.csv.open("x", newline="", encoding="utf8") as output:
            writer = csv.DictWriter(
                output,
                fieldnames=list(dict.fromkeys(key for row in rows.values() for key in row)),
                lineterminator="\n",
            )
            writer.writeheader()
            for name in names:
                if name not in rows:
                    continue
                row = rows[name].copy()
                if "periods" in row:
                    row["periods"] = json.dumps(row["periods"], separators=(",", ":"))
                writer.writerow(row)
    times = [row["seconds"] for row in rows.values() if row["status"] == "solved"]
    print(
        f"{len(times)}/{len(names)} cycles verified, {len(rows) - len(times)} unknown, "
        f"{len(names) - len(rows)} missing."
    )
    if times:
        print(
            f"Recorded solve times in seconds, median {median(times):.6f}, "
            f"max {max(times):.6f}, sum {sum(times):.6f}, within 10s {sum(t <= 10 for t in times)}"
        )


if __name__ == "__main__":
    main()
