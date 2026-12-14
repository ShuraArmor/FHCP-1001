"""Independent verifier for one-based FHCP JSONL witnesses, optionally XZ-compressed."""

import argparse
import csv
import json
import lzma
from pathlib import Path
import re
from statistics import median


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


def verify(graphs, logs, expected):
    rows = {}
    for log in logs:
        opener = lzma.open if log.suffix == ".xz" else open
        with opener(log, "rt", encoding="utf8") as stream:
            for line in stream:
                row = json.loads(line)
                name = row["file"]
                if name in rows or name not in expected:
                    raise ValueError(f"Duplicate or unexpected graph {name}")
                if row["status"] != "solved":
                    raise ValueError(f"{name}: no witness")
                check(graphs / name, row.pop("cycle"))
                rows[name] = row
    missing = expected - rows.keys()
    if missing:
        raise ValueError(f"{len(missing)} missing, including {min(missing)}")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphs", type=Path)
    parser.add_argument("logs", type=Path, nargs="+")
    parser.add_argument("--ids", type=int, nargs="+", help="Default checks all 1001 IDs")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    names = [f"graph{i}.hcp" for i in args.ids or range(1, 1002)]
    rows = verify(args.graphs, args.logs, set(names))
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf8") as output:
            writer = csv.DictWriter(
                output,
                fieldnames=list(dict.fromkeys(key for row in rows.values() for key in row)),
                lineterminator="\n",
            )
            writer.writeheader()
            for name in names:
                row = rows[name].copy()
                if "periods" in row:
                    row["periods"] = json.dumps(row["periods"], separators=(",", ":"))
                writer.writerow(row)
    times = [row["seconds"] for row in rows.values()]
    print(f"{len(rows)} verified, median {median(times):.6f}s, max {max(times):.6f}s")


if __name__ == "__main__":
    main()
