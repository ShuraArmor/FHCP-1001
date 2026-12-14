"""Regression checks for the public timing and verification commands."""

import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import verify_python
from tools.benchmark import partitions


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.graph = self.root / "graph1.hcp"
        self.graph.write_text("DIMENSION : 3\nEDGE_DATA_SECTION\n1 2\n2 3\n3 1\n-1\n")
        self.log = self.root / "sample.jsonl"
        self.row = dict(
            file=self.graph.name, status="solved", seconds=0.25, cycle=[1, 2, 3]
        )

    def command(self, *args):
        return subprocess.run(
            [
                sys.executable,
                verify_python.__file__,
                self.root,
                self.log,
                "--ids",
                "1",
                *args,
            ],
            capture_output=True,
            text=True,
        )

    def test_valid_and_invalid_times(self):
        for seconds in [
            0,
            0.5,
            -1,
            float("nan"),
            float("inf"),
            -float("inf"),
            True,
            "2.5",
            None,
            10**400,
        ]:
            with self.subTest(seconds=seconds):
                self.row["seconds"] = seconds
                self.log.write_text(json.dumps(self.row) + "\n")
                if type(seconds) in (int, float) and 0 <= seconds <= 0.5:
                    self.assertIn(
                        self.graph.name,
                        verify_python.verify(self.root, [self.log], {self.graph.name}),
                    )
                else:
                    with self.assertRaisesRegex(ValueError, "nonnegative"):
                        verify_python.verify(self.root, [self.log], {self.graph.name})

    def test_duplicate_ids_and_output_protection(self):
        original = json.dumps(self.row) + "\n"
        self.log.write_text(original)
        result = self.command("1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Duplicate graph IDs", result.stderr)
        self.assertNotEqual(self.command("--csv", self.log).returncode, 0)
        self.assertEqual(self.log.read_text(), original)
        out = self.root / "timing.csv"
        result = self.command("--csv", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        with out.open() as f:
            self.assertEqual([r["seconds"] for r in csv.DictReader(f)], ["0.25"])

    def test_archive_digest(self):
        verify_python.check_archive()
        with patch.object(verify_python, "RESULTS", self.root):
            (self.root / "checksums.sha256").write_text(
                "0" * 64 + f"  {self.root.name}/sample.jsonl\n"
            )
            self.log.write_text("altered result")
            with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
                verify_python.check_archive()

    def test_partial_run_never_counts_missing_or_unknown_as_solved(self):
        unknown = dict(
            self.row, file="graph2.hcp", status="unknown", cycle=None, seconds=90
        )
        self.log.write_text(json.dumps(self.row) + "\n" + json.dumps(unknown) + "\n")
        self.assertNotEqual(self.command("2", "3").returncode, 0)
        result = self.command("2", "3", "--allow-incomplete")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1/3 cycles verified, 1 unknown, 1 missing", result.stdout)
        self.assertIn("max 0.250000", result.stdout)
        self.row["cycle"] = [1, 2, 2]
        self.log.write_text(json.dumps(self.row) + "\n")
        self.assertNotEqual(self.command("--allow-incomplete").returncode, 0)

    def test_work_distribution(self):
        batches = partitions()
        self.assertEqual(len(batches), 5)
        self.assertEqual(
            sorted(i for batch in batches for i in batch), list(range(1, 1002))
        )
        for j, batch in enumerate(batches):
            self.assertEqual(batch, sorted(batch, reverse=True))
            self.assertTrue(all(i % 5 == j for i in batch))
