"""A tour can be rotated or reversed without producing a new answer."""

import unittest
from tools.compare import NATIVE, PYTHON, alternative_counts, canonical


class ReferenceTests(unittest.TestCase):
    def test_rotation_and_reverse(self):
        edges = {(1, 2), (2, 3), (3, 4), (4, 1), (1, 3), (2, 4)}
        a = canonical([1, 2, 3, 4], 4, edges)
        self.assertEqual(a, canonical([3, 4, 1, 2], 4, edges))
        self.assertEqual(a, canonical([2, 1, 4, 3], 4, edges))
        self.assertNotEqual(a, canonical([1, 3, 2, 4], 4, edges))

    def test_checks_closure_and_repetition(self):
        with self.assertRaises(ValueError):
            canonical([1, 2, 3], 3, {(1, 2), (2, 3)})
        with self.assertRaises(ValueError):
            canonical([1, 2, 2], 3, {(1, 2), (2, 2)})

    def test_runs_share_alternatives_and_exclude_the_reference(self):
        tours = {
            "v1": "official",
            "v1_permuted": "other",
            "native": "other",
            NATIVE: "shared",
            PYTHON: "shared",
            "frontier-original": "official",
        }
        self.assertEqual(
            alternative_counts(tours, "official"),
            dict(
                native=1,
                python_original=1,
                current=1,
                all_python=1,
                all_native=2,
                previous=1,
                combined=2,
            ),
        )
