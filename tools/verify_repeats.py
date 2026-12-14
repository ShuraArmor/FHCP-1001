"""Verify the native replays against the original FHCP graphs and timing table."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
import tarfile

if __package__:
    from .verify_python import RESULTS, check, check_archive, check_inputs
else:
    from verify_python import RESULTS, check, check_archive, check_inputs

FULL = tuple(f"full-{i}" for i in range(1, 6))
STRESS = tuple(f"stress-{i}" for i in range(1, 9))
STRESS_IDS = [710, 725, 993, 392, 566, 595, 651, 677, 678, 744, 761, 960, 888, 899, 904]


def member(archive, name):
    entry = archive.next()
    if entry is None or entry.name != name or not entry.isfile():
        raise ValueError(f"Expected regular file {name}")
    return archive.extractfile(entry)


def summarize(tag, info, records, graphs):
    """Recompute one row. Tests without external data check metadata only."""
    full = tag in FULL
    ids = range(1, 1002) if full else STRESS_IDS
    if info["input"] != ("original" if full else ids) or info["verified"] != len(ids):
        raise ValueError(f"{tag}: unexpected inputs or coverage")
    wall = info["native_process_wall_seconds"]
    if not math.isfinite(wall) or wall <= 0:
        raise ValueError(f"{tag}: invalid wall time")
    times = {}
    retries = 0
    for graph_id, record in zip(ids, records, strict=True):
        name = f"graph{graph_id}.hcp"
        if record["file"] != name or record["status"] != "solved" or not record["cycle"]:
            raise ValueError(f"{tag}: expected a solved record for {name}")
        t = record["seconds"]
        attempts = record["attempts"]
        if type(t) not in (float, int) or not math.isfinite(t) or t < 0:
            raise ValueError(f"{tag}: invalid time for {name}")
        if type(attempts) is not int or attempts not in (1, 2, 3):
            raise ValueError(f"{tag}: invalid attempt count for {name}")
        if graphs is not None:
            check(graphs / name, record["cycle"])
        times[name] = t
        retries += attempts - 1
    return dict(
        run=tag,
        verified=str(len(times)),
        wall_seconds=f"{wall:.6f}",
        solve_sum_seconds=f"{sum(times.values()):.6f}",
        median_ms=f"{median(times.values()) * 1000:.3f}",
        max_seconds=f"{max(times.values()):.6f}",
        slowest=max(times, key=times.get),
        within_10s=str(sum(t <= 10 for t in times.values())),
        retries=str(retries),
    )


def replays(graphs):
    # Read one record at a time, without unpacking the archive to disk.
    with (
        (RESULTS / "repeats.csv").open() as table,
        tarfile.open(RESULTS / "repeats.tar.xz", "r|xz") as archive,
    ):
        for tag, expected in zip(FULL + STRESS, csv.DictReader(table), strict=True):
            with member(archive, f"{tag}.json") as meta:
                info = json.load(meta)
            with member(archive, f"{tag}.jsonl") as log:
                actual = summarize(tag, info, map(json.loads, log), graphs)
            if actual != expected:
                raise ValueError(f"{tag}: summary differs from repeats.csv")
            yield actual
        if archive.next() is not None:
            raise ValueError("Unexpected extra replay data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphs", type=Path)
    args = parser.parse_args()
    check_archive()
    check_inputs(args.graphs)
    print("Archive checksums and FHCP input digest match.", flush=True)
    walls = []
    quick = total = stress = 0
    for row in replays(args.graphs):
        print(f"{row['run']}: {row['verified']} cycles verified, summary matches.", flush=True)
        if row["run"] in FULL:
            walls.append(float(row["wall_seconds"]))
            quick += int(row["within_10s"])
            total += int(row["verified"])
        else:
            stress += int(row["verified"])
    print(f"Full runs: {total} verified, {quick} within 10 s, median wall {median(walls):.2f} s.")
    print(f"Stress runs: {stress} verified.")


if __name__ == "__main__":
    main()
