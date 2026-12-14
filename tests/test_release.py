"""Verify public timing tables against the corresponding solver records."""

import csv
import json
import lzma
from pathlib import Path
from statistics import median
import unittest

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


class ReleaseTests(unittest.TestCase):
    def test_benchmark_tables(self):
        expected = {f"graph{i}.hcp" for i in range(1, 1002)}
        docs = [
            (ROOT / name).read_text(encoding="utf8")
            for name in ("README.md", "docs/zh.md")
        ]
        periods = {}
        for run in (
            "native-auto",
            "python-gh",
            "native",
            "frontier-original",
            "frontier-shuffled",
        ):
            with self.subTest(run=run):
                with (RESULTS / f"{run}.csv").open() as f:
                    table = list(csv.DictReader(f))
                self.assertEqual(len(table), len(expected))
                rows = {r["file"]: r for r in table}
                self.assertEqual(set(rows), expected)
                plans = {}
                with lzma.open(RESULTS / f"{run}.jsonl.xz", "rt") as f:
                    for line in f:
                        record = json.loads(line)
                        name = record["file"]
                        row = rows.pop(name)
                        self.assertEqual(record["status"], "solved")
                        self.assertTrue(record["cycle"])
                        for key, field in row.items():
                            value = record.get(key)
                            if key == "periods" and field:
                                self.assertEqual(value, json.loads(field))
                                plans[name] = value
                            else:
                                self.assertEqual(
                                    field, "" if value is None else str(value)
                                )
                self.assertFalse(rows)
                if run != "native":
                    periods[run] = plans
                if run in ("native-auto", "python-gh"):
                    times = [float(r["seconds"]) for r in table]
                    for doc in docs:
                        (line,) = [
                            s
                            for s in doc.splitlines()
                            if s.startswith("|") and f"{run}.csv" in s
                        ]
                        fields = [v.strip(" *") for v in line.strip("|").split("|")]
                        self.assertEqual(
                            fields[1:4],
                            [
                                f"{len(times):,}",
                                "100%",
                                f"{sum(t <= 10 for t in times):,}",
                            ],
                        )
                        self.assertEqual(
                            fields[4].split()[0], f"{median(times) * 1000:.3f}"
                        )
        self.assertTrue(periods["native-auto"])
        for run, plans in periods.items():
            self.assertEqual(plans, periods["native-auto"], run)

    def test_alternative_counts(self):
        with (RESULTS / "comparison.csv").open() as f:
            table = list(csv.DictReader(f))
        self.assertEqual([int(row["graph"]) for row in table], list(range(1, 1002)))
        with (ROOT / "archive/evidence/StructHCP-table5-17.csv").open() as f:
            hard = {r["graph"] for r in csv.DictReader(f)}
        self.assertEqual(len(hard), 17)
        self.assertEqual({r["graph"] for r in table if int(r["hard17"])}, hard)
        for name in ("README.md", "docs/zh.md"):
            text = (ROOT / name).read_text(encoding="utf8")
            lines = [s for s in text.splitlines() if s.startswith("|")][-4:]
            for key, line in zip(
                ("native", "python_original", "current", "combined"), lines, strict=True
            ):
                counts = [int(row[key]) for row in table]
                values = [
                    sum(v > 0 for v in counts),
                    sum(counts),
                    sum(int(r[key]) for r in table if r["graph"] in hard),
                ]
                self.assertEqual(
                    [s.strip(" *") for s in line.split("|")[2:5]],
                    [f"{v:,}" for v in values],
                )

        details = (ROOT / "docs/results.md").read_text(encoding="utf8").splitlines()
        for key in list(table[0])[3:]:
            (line,) = [s for s in details if s.startswith(f"| {key} |")]
            counts = [int(r[key]) for r in table]
            totals = [
                sum(x > 0 for x in counts),
                sum(counts),
                sum(int(r[key]) for r in table if r["graph"] in hard),
            ]
            self.assertEqual(
                [s.strip() for s in line.split("|")[3:6]], [f"{v:,}" for v in totals]
            )
