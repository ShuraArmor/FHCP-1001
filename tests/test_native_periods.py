"""Compile the CPU period search and check it against exhaustive orientations."""

from pathlib import Path
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory
import unittest

from fhcp.graph import Field
from fhcp.routes import rooms
from test_periods import exhaustive, ring

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(which("g++"), "C++17 compiler unavailable")
class NativePeriodTests(unittest.TestCase):
    def test_discovery_matches_exhaustive_search(self):
        examples = []
        for n, mixed in [(3, False), (3, True), (4, False), (5, False), (7, False)]:
            net, _ = rooms(Field(ring(n, mixed)))
            p, b = exhaustive(net)
            for limit in sorted({16, min(b - 1, 16)}):
                rows = [f"{n} {limit}"]
                for i, choices in enumerate(net.adj[0]):
                    # Alternate the link order to exercise orientation signs.
                    a, c = choices
                    rows.append(f"{c} {a}" if i % 2 else f"{a} {c}")
                examples.append(
                    ("\n".join(rows), (p, b) if max(p, b) <= limit else (0, 0))
                )
        with TemporaryDirectory() as tmp:
            exe = Path(tmp) / "check.exe"
            run(
                [
                    "g++",
                    "-std=c++17",
                    "-O1",
                    "-fopenmp",
                    str(ROOT / "tests/period_probe.cpp"),
                    "-o",
                    str(exe),
                ],
                check=True,
            )
            result = run(
                [str(exe)],
                input="\n".join(row for row, _ in examples) + "\n",
                capture_output=True,
                text=True,
                check=True,
                timeout=45,
            )
        self.assertEqual(
            [tuple(map(int, s.split())) for s in result.stdout.splitlines()],
            [answer for _, answer in examples],
        )
