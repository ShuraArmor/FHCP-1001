"""Run with python -m unittest discover -s tests after installing igraph==1.0.0."""
import csv
import itertools
from pathlib import Path
import random
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from canonical import normalize, restore


def record(n, edges):
    return struct.pack('<ii', n, len(edges)) + b''.join(struct.pack('<ii', *e) for e in edges)


class CanonicalTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.path = Path(td.name)

    def test_all_labelings_and_round_trip(self):
        rng = random.Random(711)
        n = 6
        cycle = [(v, (v+1) % n) for v in range(n)]
        # Test a symmetric cycle as well as a graph with chords.
        for chords in ([], [(0, 2), (0, 3), (1, 4)]):
            inputs = []
            for labels in itertools.permutations(range(n)):
                edges = [(labels[u], labels[v]) for u, v in cycle+chords]
                rng.shuffle(edges)
                inputs.append([e if rng.randrange(2) else e[::-1] for e in edges])
            root = self.path / str(len(chords))
            root.mkdir()
            (root/'raw').write_bytes(b''.join(record(n, es) for es in inputs))
            maps = normalize(root/'raw', root/'normalized')
            size = len(record(n, inputs[0]))
            data = (root/'normalized').read_bytes()
            self.assertEqual(len(maps), 720)
            self.assertEqual(data, data[:size] * len(inputs))
            self.assertEqual(len({x.digest for x in maps}), 1)
            edges = list(struct.iter_unpack('<ii', data[8:size]))
            inv = [maps[0].original.index(i) for i in range(n)]
            for mapping, given in zip(maps, inputs):
                p = mapping.original
                self.assertEqual({tuple(sorted((p[u],p[v]))) for u,v in edges},
                                 {tuple(sorted(e)) for e in given})
            tour = ' '.join(map(str, inv))
            (root/'solutions').write_text(''.join(
                f'{i} test 1.25 1 0 0 0 0 {tour}\n' for i in range(1, len(inputs)+1)))
            restore(maps, root/'solutions', root/'back', root/'report')
            for line, given in zip((root/'back').read_text().splitlines(), inputs, strict=True):
                q = list(map(int, line.split()[8:]))
                self.assertEqual(sorted(q), list(range(n)))
                E = {tuple(sorted(pair)) for pair in given}
                self.assertTrue(all(tuple(sorted(e)) in E for e in zip(q, q[1:]+q[:1])))
            with (root/'report').open() as f:
                for r in csv.DictReader(f):
                    self.assertAlmostEqual(float(r['total_ms']), 1.25 + float(r['normalize_ms'])
                                           + float(r['restore_ms']), places=5)

    def test_preserve_miss_and_reject_invalid_output(self):
        d = self.path
        (d/'raw').write_bytes(record(3, [(0, 1), (1, 2), (2, 0)]))
        maps = normalize(d/'raw', d/'norm')
        (d/'miss').write_text('1 split 5000 1 0 0 0 0\n')
        restore(maps, d/'miss', d/'back', d/'report')
        self.assertEqual(len((d/'back').read_text().split()), 8)
        (d/'invalid').write_text('1 split 1 1 0 0 0 0 0 -1 1\n')
        with self.assertRaises(ValueError):
            restore(maps, d/'invalid', d/'bad', d/'report2')


if __name__ == '__main__':
    unittest.main()
