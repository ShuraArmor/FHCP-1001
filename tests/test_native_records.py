"""Test the C++ record format without a GPU or the FHCP data."""

import unittest

from cpp.run import decode_record


class NativeRecordTests(unittest.TestCase):
    def test_restored_components_are_separate_from_the_tour(self):
        row = decode_record("2 courses 125 1 2 0 0 3 3 9 4 4 12 0 2 1", "sample.hcp", 2)
        self.assertEqual(row["cycle"], [1, 3, 2])
        self.assertEqual(row["seconds"], 0.125)
        self.assertEqual(
            row["periods"],
            [
                dict(regions=3, p_length=3, b_return=9, restored=True),
                dict(regions=4, p_length=4, b_return=12, restored=True),
            ],
        )

    def test_unknown_has_no_cycle_or_periods(self):
        row = decode_record("1 split 5000 3 0 0 0", "sample.hcp", 1)
        self.assertEqual(row["status"], "unknown")
        self.assertIsNone(row["cycle"])
        self.assertNotIn("periods", row)

    def test_invalid_header_or_periods(self):
        for line in (
            "2 split 1 1 0 0 0",
            "1 split 1 1 0 0",
            "1 split nan 1 0 0 0",
            "1 split 1 0 0 0 0",
            "1 courses 12 1 -1 0 0",
            "1 courses 12 1 1 0 0 3 3 9",
            "1 courses 12 1 1 0 0 3 3 21 0 1 2",
        ):
            with self.subTest(line=line), self.assertRaises(ValueError):
                decode_record(line, "sample.hcp", 1)
