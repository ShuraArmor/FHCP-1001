"""Check recorded summaries offline and exercise the replay verifier on a small graph."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.verify_repeats import FULL, STRESS, STRESS_IDS, replays, summarize


class RepeatTests(unittest.TestCase):
    def test_runs_match_archive(self):
        rows = list(replays(None))
        self.assertEqual([row["run"] for row in rows], list(FULL + STRESS))
        self.assertEqual(len(set(STRESS_IDS)), 15)
        self.assertEqual(sum(int(r["verified"]) for r in rows), 5125)

    def test_reject_incomplete_or_invalid_run(self):
        info = dict(input=STRESS_IDS, verified=15, native_process_wall_seconds=1.0)
        records = [
            dict(file=f"graph{i}.hcp", status="solved", seconds=0.01, attempts=1, cycle=[1, 2, 3])
            for i in STRESS_IDS
        ]
        with self.assertRaises(ValueError):
            summarize("stress-1", info, records[:-1], None)
        with TemporaryDirectory() as tmp:
            graphs = Path(tmp)
            (graphs / records[0]["file"]).write_text(
                "DIMENSION: 3\nEDGE_DATA_SECTION\n1 2\n2 3\n-1\n"
            )
            with self.assertRaisesRegex(ValueError, "missing edge 3-1"):
                summarize("stress-1", info, records, graphs)
        for change in (dict(attempts=0), dict(seconds=float("nan")), dict(status="unknown")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                summarize("stress-1", info, [records[0] | change, *records[1:]], None)
