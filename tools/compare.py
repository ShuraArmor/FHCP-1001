"""Count verified cycles absent from each graph's official .tou file."""

import argparse
from array import array
from collections import defaultdict
import csv
import io
import json
import lzma
from pathlib import Path
import random
import re
import sys

if __package__:
    from .verify_python import check_archive, check_inputs
else:
    from verify_python import check_archive, check_inputs

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
ARCHIVE = ROOT / "archive"
sys.path.insert(0, str(ARCHIVE / "tools"))
from tours import convert  # noqa: E402

ORIGINAL, SHUFFLED = "frontier-original", "frontier-shuffled"


def canonical(path, n, edges):
    """Validate before rotating to 1 and picking a direction. Ignore no other symmetries."""
    if len(path) != n or set(path) != set(range(1, n + 1)):
        raise ValueError("Missing or repeated vertex")
    for u, v in zip(path, path[1:] + path[:1]):
        if (u, v) not in edges and (v, u) not in edges:
            raise ValueError(f"Missing edge {u}--{v}")
    i = path.index(1)
    seq = path[i:] + path[:i]
    if seq[1] > seq[-1]:
        seq = [1] + seq[:0:-1]
    return tuple(seq)


def logs():
    # Only count the manifest's fixed set of runs, never user-generated files.
    runs = defaultdict(dict)
    for line in (RESULTS / "checksums.sha256").read_text().splitlines():
        _, filename = line.split()
        if not filename.endswith(".jsonl.xz"):
            continue
        path = ROOT / filename
        source = path.name.removesuffix(".jsonl.xz")
        with lzma.open(path, "rt") as stream:
            for line in stream:
                row = json.loads(line)
                if row["status"] != "solved":
                    continue
                i = int(re.fullmatch(r"graph(\d+)\.hcp", row["file"])[1])
                if source in runs[i] or any(type(v) is not int for v in row["cycle"]):
                    raise ValueError(
                        f"Duplicate or malformed record in {source}, graph {i}"
                    )
                runs[i][source] = array("H", row["cycle"])
    if set(runs) != set(range(1, 1002)):
        raise ValueError("Unexpected set of graph IDs")
    return runs


def rows(graphs, official):
    runs = logs()
    with (ARCHIVE / "evidence/StructHCP-table5-17.csv").open() as f:
        hard = {int(r["graph"]) for r in csv.DictReader(f)}
    # Decode the two v1 logs and invert the exact vertex shuffle used by that release.
    raw = [io.BytesIO(convert(graphs, j)) for j in (0, 1)]
    rng = random.Random(20261213)
    for i in range(1, 1002):
        data = (graphs / f"graph{i}.hcp").read_text()
        n = int(re.search(r"DIMENSION\s*:\s*(\d+)", data)[1])
        values = map(int, data.split("EDGE_DATA_SECTION")[1].split("-1")[0].split())
        edges = set(zip(values, values, strict=True))
        text = (official / f"graph{i}.hcp.tou").read_text()
        ref = canonical(
            list(map(int, text.split("TOUR_SECTION")[1].split("-1")[0].split())),
            n,
            edges,
        )
        inputs = runs.pop(i)
        labels = list(range(n))
        rng.shuffle(labels)
        rng.shuffle(list(range(len(edges))))  # advance RNG past the edge permutation
        inverse = [None] * n
        for u, v in enumerate(labels):
            inverse[v] = u + 1
        for j, log in enumerate(raw):
            fields = log.readline().split()
            if int(fields[0]) != i:
                raise ValueError(f"Archive order differs at graph {i}")
            inputs[("v1", "v1_permuted")[j]] = [
                inverse[int(v)] if j else int(v) + 1 for v in fields[8:]
            ]
        tours = {k: canonical(list(q), n, edges) for k, q in inputs.items()}
        py = {v for k, v in tours.items() if k not in {"native", "v1", "v1_permuted"}}
        current_py = {tours[ORIGINAL], tours[SHUFFLED]}
        cpp = {tours["v1"], tours["v1_permuted"]}
        yield dict(
            graph=i,
            vertices=n,
            hard17=int(i in hard),
            python_original=int(tours[ORIGINAL] != ref),
            python_shuffled=int(tours[SHUFFLED] != ref),
            native=int(tours["native"] != ref),
            python_pair=len(current_py - {ref}),
            current=len((current_py | {tours["native"]}) - {ref}),
            all_python=len(py - {ref}),
            previous=len((py | cpp) - {ref}),
            combined=len(set(tours.values()) - {ref}),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphs", type=Path)
    parser.add_argument("official", type=Path, help="Extracted FHCPCS_sols.7z")
    parser.add_argument(
        "--csv",
        type=Path,
        help="Write a new file instead of checking the published table",
    )
    args = parser.parse_args()
    check_inputs(args.graphs)
    check_archive()
    table = list(rows(args.graphs, args.official))
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=table[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(table)
    if args.csv:
        with args.csv.open("x", newline="") as f:
            f.write(output.getvalue())
    elif output.getvalue() != (RESULTS / "comparison.csv").read_text():
        raise SystemExit("Recomputed counts differ from results/comparison.csv")
    for key in list(table[0])[3:]:
        print(
            key,
            sum(r[key] for r in table),
            "cycles on",
            sum(r[key] > 0 for r in table),
            "graphs, including",
            sum(r[key] for r in table if r["hard17"]),
            "cycles on the 17",
        )


if __name__ == "__main__":
    main()
