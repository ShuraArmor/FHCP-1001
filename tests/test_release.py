"""Verify public timing tables against the corresponding solver records."""

import csv
import json
import lzma
from pathlib import Path
from statistics import median
import unittest

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def hard_graphs():
    with (ROOT / "archive/evidence/StructHCP-table5-17.csv").open() as f:
        return {r["graph"] for r in csv.DictReader(f)}


class ReleaseTests(unittest.TestCase):
    def test_headline_and_wall_times(self):
        with (RESULTS / "repeats.csv").open() as f:
            runs = [r for r in csv.DictReader(f) if r["run"].startswith("full-")]
        self.assertEqual(len(runs), 5)
        wall = median(float(r["wall_seconds"]) for r in runs)
        quick = sum(int(r["within_10s"]) for r in runs)
        native = json.loads((RESULTS / "native-auto.json").read_text())
        python = json.loads((RESULTS / "python-gh.json").read_text())
        for name in ("README.md", "docs/zh.md"):
            text = (ROOT / name).read_text(encoding="utf8")
            title = text.splitlines()[0]
            self.assertIn(f"{native['verified']:,}", title)
            self.assertIn(f"{wall:.2f}", text.split("##", 1)[0])
            self.assertIn(f"{native['native_process_wall_seconds']:.3f}", text)
            self.assertIn(f"{python['worker_wall_seconds']:.2f}", text)
            self.assertIn(f"{quick:,}", text)
            (summary,) = [
                line for line in text.splitlines() if line.startswith("|") and "repeats.csv" in line
            ]
            counts = [int(row["within_10s"]) for row in runs]
            medians = [float(row["median_ms"]) for row in runs]
            self.assertIn(f"{min(counts):,}–{max(counts):,}", summary)
            self.assertIn(f"{min(medians):.3f}–{max(medians):.3f}", summary)
            for i, row in enumerate(runs, 1):
                (line,) = [s for s in text.splitlines() if s.startswith(f"| {i} |")]
                fields = [v.strip().split()[0] for v in line.strip("|").split("|")]
                self.assertEqual(
                    fields[1:],
                    [
                        f"{int(row['verified']):,}",
                        f"{float(row['wall_seconds']):.2f}",
                        row["median_ms"],
                        f"{float(row['max_seconds']):.3f}",
                        row["retries"],
                    ],
                )
                self.assertIn(f"#{row['slowest'][5:-4]})", line)

    def test_benchmark_tables(self):
        expected = {f"graph{i}.hcp" for i in range(1, 1002)}
        docs = [(ROOT / name).read_text(encoding="utf8") for name in ("README.md", "docs/zh.md")]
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
                                self.assertEqual(field, "" if value is None else str(value))
                self.assertFalse(rows)
                if run != "native":
                    periods[run] = plans
                if run in ("native-auto", "python-gh"):
                    times = [float(r["seconds"]) for r in table]
                    hard = {f"graph{i}.hcp" for i in hard_graphs()}
                    subset = [float(r["seconds"]) for r in table if r["file"] in hard]
                    self.assertEqual(len(subset), 17)
                    details = (ROOT / "docs/results.md").read_text(encoding="utf8")
                    self.assertIn(f"{sum(subset):.2f}", details)
                    for doc in docs:
                        paragraph = doc.split(
                            "## 17 " if "## 17 " in doc else "## Performance on the 17 ", 1
                        )[1].split("##", 1)[0]
                        self.assertIn(f"{median(subset):.3f}", paragraph)
                        if run == "native-auto":
                            self.assertIn(f"{max(subset):.3f}", paragraph)
                            self.assertIn(f"{sum(times):.3f}", doc)
                        (line,) = [
                            s for s in doc.splitlines() if s.startswith("|") and f"{run}.csv" in s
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
                        self.assertEqual(fields[4].split()[0], f"{median(times) * 1000:.3f}")
        periodic = periods["native-auto"]
        self.assertEqual(len(periodic), 18)
        self.assertEqual(len(periodic.keys() & {f"graph{i}.hcp" for i in hard_graphs()}), 8)
        self.assertEqual(
            {
                (p["p_length"], p["b_return"])
                for plans in periods["native-auto"].values()
                for p in plans
            },
            {(10, 14)},
        )
        for run, plans in periods.items():
            self.assertEqual(plans, periods["native-auto"], run)

    def test_alternative_counts(self):
        with (RESULTS / "comparison.csv").open() as f:
            table = list(csv.DictReader(f))
        self.assertEqual([int(row["graph"]) for row in table], list(range(1, 1002)))
        hard = hard_graphs()
        self.assertEqual(len(hard), 17)
        self.assertEqual({r["graph"] for r in table if int(r["hard17"])}, hard)
        self.assertGreaterEqual(min(int(r["combined"]) for r in table if r["graph"] in hard), 2)

        def totals(key):
            counts = [int(row[key]) for row in table]
            return [
                f"{sum(v > 0 for v in counts):,}",
                f"{sum(counts):,}",
                f"{sum(int(r[key]) for r in table if r['graph'] in hard):,}",
            ]

        for name, heading in (("README.md", "Runs included"), ("docs/zh.md", "统计范围")):
            text = (ROOT / name).read_text(encoding="utf8")
            section = text.split(f"| {heading} |", 1)[1].split("\n\n", 1)[0]
            lines = section.splitlines()[2:]
            for key, line in zip(
                ("native", "python_original", "current", "combined"), lines, strict=True
            ):
                self.assertEqual([s.strip(" *") for s in line.split("|")[2:5]], totals(key))

        details = (ROOT / "docs/results.md").read_text(encoding="utf8").splitlines()
        for key in list(table[0])[3:]:
            (line,) = [s for s in details if s.startswith(f"| {key} |")]
            self.assertEqual([s.strip() for s in line.split("|")[3:6]], totals(key))
