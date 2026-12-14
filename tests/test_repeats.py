"""Recompute timing statistics directly from the native replay logs."""

import csv
import json
from pathlib import Path
from statistics import median
import tarfile
import unittest

RESULTS = Path(__file__).resolve().parents[1] / "results"


class RepeatTests(unittest.TestCase):
    def test_runs_match_archive(self):
        with (RESULTS / "repeats.csv").open() as f:
            summary = list(csv.DictReader(f))
        full = [f"full-{i}" for i in range(1, 6)]
        stress = [f"stress-{i}" for i in range(1, 9)]
        self.assertEqual([row["run"] for row in summary], full + stress)

        # Stream the tar file once. No extraction to the working directory.
        targets = None
        with tarfile.open(RESULTS / "repeats.tar.xz", "r|xz") as archive:
            for row in summary:
                tag = row["run"]
                with self.subTest(run=tag):
                    meta = archive.next()
                    self.assertEqual(meta.name, f"{tag}.json")
                    info = json.load(archive.extractfile(meta))
                    self.assertEqual(info["verified"], int(row["verified"]))
                    self.assertEqual(
                        f"{info['native_process_wall_seconds']:.6f}", row["wall_seconds"]
                    )
                    if tag in full:
                        self.assertEqual(info["input"], "original")
                        ids = range(1, 1002)
                    else:
                        ids = info["input"]
                        if targets is None:
                            targets = ids
                        self.assertEqual(ids, targets)
                        self.assertEqual(len(ids), 15)
                        self.assertEqual(len(set(ids)), 15)
                        self.assertTrue({888, 899, 904}.issubset(ids))

                    member = archive.next()
                    self.assertEqual(member.name, f"{tag}.jsonl")
                    times = {}
                    retries = 0
                    for graph_id, line in zip(ids, archive.extractfile(member), strict=True):
                        record = json.loads(line)
                        self.assertEqual(record["file"], f"graph{graph_id}.hcp")
                        self.assertEqual(record["status"], "solved")
                        self.assertTrue(record["cycle"])
                        self.assertIn(record["attempts"], (1, 2, 3))
                        retries += record["attempts"] - 1
                        times[record["file"]] = record["seconds"]
                    self.assertEqual(len(times), info["verified"])
                    self.assertEqual(f"{sum(times.values()):.6f}", row["solve_sum_seconds"])
                    self.assertEqual(f"{median(times.values()) * 1000:.3f}", row["median_ms"])
                    self.assertEqual(f"{max(times.values()):.6f}", row["max_seconds"])
                    self.assertEqual(max(times, key=times.get), row["slowest"])
                    self.assertEqual(sum(t <= 10 for t in times.values()), int(row["within_10s"]))
                    self.assertEqual(retries, int(row["retries"]))
            self.assertIsNone(archive.next())
