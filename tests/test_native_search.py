"""Check SAT propagation and dense path search without CUDA or the FHCP set."""

import os
from pathlib import Path
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory
import unittest


@unittest.skipUnless(which("g++"), "C++17 compiler unavailable")
class NativeSearchTests(unittest.TestCase):
    def test_clause_propagation_and_worker_limits(self):
        source = Path(__file__).with_name("search_probe.cpp")
        with TemporaryDirectory() as tmp:
            exe = Path(tmp) / "probe.exe"
            run(["g++", "-std=c++17", "-O1", "-fopenmp", source, "-o", exe], check=True)
            for limit in ("1", "5"):
                with self.subTest(thread_limit=limit):
                    env = dict(os.environ, OMP_THREAD_LIMIT=limit, OMP_WAIT_POLICY="PASSIVE")
                    run([exe], env=env, timeout=30, check=True)
