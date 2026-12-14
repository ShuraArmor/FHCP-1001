"""Exercise label invariance, reconstruction, feedback and CPU/GPU agreement."""

import itertools
import random
import tempfile
import unittest
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from fhcp import Graph, Solver, boundary
from fhcp.graph import Field, decompose
from fhcp.plans import sequence, region_plan
from fhcp.search import search
from tools.verify_python import check, verify


def cycle(n):
    return [(v, (v + 1) % n) for v in range(n)]


def prism():
    return Graph(
        8, cycle(4) + [(x + 4, y + 4) for x, y in cycle(4)] + [(x, x + 4) for x in range(4)]
    )


class GraphTests(unittest.TestCase):
    def test_all_labelings_and_round_trip(self):
        rng = random.Random(711)
        for extra in ([], [(0, 2), (0, 3), (1, 4)]):
            reference = None
            for labels in itertools.permutations(range(6)):
                edges = [(labels[u], labels[v]) for u, v in cycle(6) + extra]
                rng.shuffle(edges)
                graph = Graph(6, [pair if rng.getrandbits(1) else pair[::-1] for pair in edges])
                normalized, original = graph.canonical()
                if reference is None:
                    reference = normalized.edges
                    witness = [original.index(labels[i]) for i in range(6)]
                self.assertEqual(normalized.edges, reference)
                self.assertTrue(graph.verify([original[i] for i in witness]))

    def test_forced_and_premature_closure(self):
        self.assertTrue(Field(Graph(6, cycle(6))).valid)
        two = Graph(6, cycle(3) + [(x + 3, y + 3) for x, y in cycle(3)])
        self.assertFalse(Field(two).valid)
        self.assertIsNone(two.tour(range(6)))

    def test_cut_and_expansion(self):
        left = list(itertools.combinations(range(4), 2))
        g = Graph(8, left + [(x + 4, y + 4) for x, y in left] + [(0, 4), (1, 5)])
        forced, pieces = decompose(g)
        self.assertEqual(set(forced), {12, 13})
        self.assertEqual(len(pieces), 2)
        engine = Solver("cpu")
        for part, origin in pieces:
            take = engine.piece(Field(part), perf_counter() + 30)
            forced.extend(origin[e] for e in take if origin[e] >= 0)
        self.assertTrue(g.verify(g.tour(forced)))

    def test_narrow_components_after_relabeling(self):
        # Two prisms joined by a two-edge cut. Each local tour must include
        # the virtual return, which is removed before joining the real edges.
        edges = prism().edges
        graph = Graph(16, edges + [(u + 8, v + 8) for u, v in edges] + [(0, 8), (1, 9)])
        labels = list(range(graph.n))
        random.Random(42).shuffle(labels)
        shuffled = Graph(graph.n, [(labels[v], labels[u]) for u, v in reversed(graph.edges)])
        for device in ("cpu", "auto"):
            engine = Solver(device)
            for g in (graph, shuffled, shuffled.canonical()[0]):
                with self.subTest(device=engine.device, first=g.edges[0]):
                    required, pieces = decompose(g)
                    self.assertEqual(len(pieces), 2)
                    with patch.object(
                        engine, "tree", side_effect=AssertionError("skipped frontier")
                    ):
                        for piece, origin in pieces:
                            self.assertIn(-1, origin)
                            chosen = engine.piece(Field(piece), perf_counter() + 30)
                            self.assertTrue(piece.tour(chosen))
                            required.extend(origin[e] for e in chosen if origin[e] >= 0)
                    self.assertTrue(g.verify(g.tour(required)))

    def test_boolean_search_and_nonhamiltonian(self):
        engine = Solver("cpu")
        g = prism()
        self.assertTrue(g.verify(g.tour(search(Field(g), perf_counter() + 10))))
        self.assertTrue(g.verify(engine.solve(g)))
        # A degree-two cover exists on the Petersen graph, but no single tour.
        p = Graph(
            10,
            cycle(5)
            + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
            + [(i, i + 5) for i in range(5)],
        )
        self.assertIsNone(search(Field(p), perf_counter() + 10))
        self.assertIsNone(engine.solve(p))

    def test_sat_fallback_keeps_time_for_second_backend(self):
        g = Graph(5, itertools.combinations(range(5), 2))
        engine = Solver("cpu")
        until = perf_counter() + 8

        def stalled_first(f, deadline, backend):
            if backend == "m22":
                self.assertLess(deadline, until)
                return None
            self.assertEqual(deadline, until)
            return search(f, deadline, backend)

        with (
            # An invalid frontier candidate must also fall through to search.
            patch.object(engine, "linear", return_value=[0]),
            patch.object(engine, "tree", return_value=None),
            patch("fhcp.solver.search", side_effect=stalled_first) as attempts,
        ):
            chosen = engine.piece(Field(g), until)
        self.assertEqual([call.args[2] for call in attempts.call_args_list], ["m22", "cadical195"])
        self.assertTrue(g.verify(g.tour(chosen)))

    def test_singleton_path_and_cuts(self):
        g = prism()
        self.assertIsNone(g.tour([]))
        self.assertFalse(g.verify(list(range(8))))
        self.assertIsNone(decompose(g))

    def test_tables(self):
        g = prism()
        steps, ids = sequence(g)
        plan = region_plan(Field(g))
        links, ops, _, _ = plan

        def validate(seq, region):
            for edges, flags in ((ids, seq), ([e for a, b, e in links], region)):
                chosen = [e for e, take in zip(edges, flags, strict=True) if take]
                self.assertTrue(g.verify(g.tour(chosen)))

        validate(boundary.linear(steps), boundary.region(ops, len(links)))
        engine = Solver("auto")
        if engine.tables:
            from fhcp import gpu

            validate(gpu.linear(steps), engine.tables.region(plan))

    def test_independent_audit(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "graph1.hcp"
            p.write_text("DIMENSION: 4\nEDGE_DATA_SECTION\n1 2\n2 3\n3 4\n1 3\n-1\n")
            with self.assertRaises(ValueError):
                check(p, [1, 2, 3, 4])
            with self.assertRaises(ValueError):
                check(p, [1, 2, 1, 3])
            with self.assertRaises(ValueError):
                verify(p.parent, [], {p.name})
            p.write_text(p.read_text().replace("1 3", "1 4"))
            check(p, [1, 2, 3, 4])
            log = p.parent / "results.jsonl"
            log.write_text(
                '{"file":"graph1.hcp","cycle":[1,2,3,4],"status":"solved","seconds":0.1}\n' * 2
            )
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                verify(p.parent, [log], {p.name})


if __name__ == "__main__":
    unittest.main()
