"""A tour can be rotated or reversed without producing a new answer."""

import unittest
from tools.compare import canonical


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
