"""Periodic networks with known, non-benchmark return times."""

from itertools import product
from math import lcm
from time import perf_counter
import unittest

from fhcp import Graph, Solver
from fhcp.graph import Field
from fhcp.periods import MAX_PERIOD, candidates, cycles, discover, orientations
from fhcp.routes import rooms


def ring(n, mixed=False):
    """Make an undirected ring of n rooms, each with six possible paths.

    Each room has two banks of 11 vertices and 11 degree-two connectors.
    The forced pairing and two alternating chains leave six through paths.
    Across a boundary a path can either keep its lane or rotate a triple.
    """
    pair = [2, 3, 4, 1, 6, 0, 8, 9, 5, 7, 10]
    exits = [4, 5, 2, 3, 0, 1]
    edges = []
    for layer in range(n):
        base = 33 * layer
        nxt = 33 * ((layer + 1) % n)
        for i, w in enumerate(pair):
            edges.extend([(base + i, base + 22 + i), (base + 22 + i, base + 11 + w)])
        for i in range(5):
            for j in (i, i + 1):
                edges.extend([(base + 6 + i, base + 11 + j), (base + 17 + i, base + j)])
        for i, w in enumerate(exits):
            stride = 2 if mixed and i >= 3 and layer == 0 else 1
            for j in (i, i // 3 * 3 + (i + stride) % 3):
                edges.append((base + 11 + w, nxt + j))
    return Graph(33 * n, edges)


def exhaustive(net):
    """Check small examples directly by testing every orientation of the triples."""
    arcs, group, tails = orientations(net)
    arcs, group = arcs.tolist(), group.tolist()
    options = []
    for state in product((0, 1), repeat=len(tails)):
        p, b = [[arcs[i][state[g] ^ d] for i, g in enumerate(group)] for d in (0, 1)]
        lengths = set(map(len, cycles(p)))
        if len(lengths) == 1:
            options.append((lengths.pop(), lcm(*map(len, cycles(b)))))
    return min(options)


class PeriodTests(unittest.TestCase):
    def test_discovery_and_original_tour(self):
        # None of these region counts passes the old divisibility-by-ten gate.
        devices = ["cpu"]
        if Solver("auto").tables is not None:
            devices.append("cuda")
        for n, mixed, expected in [
            (3, False, (3, 3)),
            (3, True, (3, 9)),
            (4, False, (4, 12)),
            (5, False, (5, 15)),
        ]:
            graph = ring(n, mixed)
            net, _ = rooms(Field(graph))
            self.assertEqual(exhaustive(net), expected)
            for device in devices:
                with self.subTest(device=device, expected=expected):
                    solver = Solver(device)
                    path = solver.solve(graph)
                    self.assertTrue(graph.verify(path))
                    self.assertEqual(solver.branch, "courses")
                    self.assertEqual(
                        solver.periods,
                        [
                            dict(
                                regions=n, p_length=expected[0], b_return=expected[1], restored=True
                            )
                        ],
                    )
                    # Per-graph diagnostics must not leak into the next solve.
                    solver.solve(Graph(3, [(0, 1), (1, 2), (2, 0)]))
                    self.assertEqual(solver.periods, [])

    def test_return_time_can_include_shorter_orbits(self):
        net, _ = rooms(Field(ring(3, True)))
        self.assertIsNone(discover(net, perf_counter() + 20, limit=8))
        plan = discover(net, perf_counter() + 20, limit=9)
        self.assertEqual(set(map(len, cycles(plan.b))), {3, 9})
        self.assertEqual(plan.b_return, 9)

    def test_limits_and_fallback(self):
        graph = ring(7)
        net, _ = rooms(Field(graph))
        # The shortest P has length 7. Its complementary return takes 21 steps.
        self.assertEqual(exhaustive(net), (7, 21))
        self.assertIsNone(discover(net, perf_counter() + 20))
        self.assertIsNone(discover(net, perf_counter() - 1))
        with self.assertRaises(ValueError):
            discover(net, perf_counter() + 20, limit=MAX_PERIOD + 1)
        engine = Solver("cpu")
        self.assertTrue(graph.verify(engine.solve(graph)))
        self.assertEqual(engine.periods, [])
        self.assertNotEqual(engine.branch, "courses")

    def test_cuda_enumerates_the_same_walks(self):
        if Solver("auto").tables is None:
            self.skipTest("CUDA unavailable")
        from fhcp import period_gpu

        net, _ = rooms(Field(ring(4)))
        arcs, _, _ = orientations(net)
        for length in range(1, MAX_PERIOD + 1):
            with self.subTest(length=length):
                self.assertEqual(
                    sorted(candidates(arcs, length).tolist()),
                    sorted(period_gpu.candidates(arcs, length).tolist()),
                )
