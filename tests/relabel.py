"""Repeat the previously unstable cases on ten new orderings, checking every cycle."""
import argparse
import csv
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from blind_run import prepare, check
from canonical import normalize, restore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graphs', type=Path)
    parser.add_argument('--out', type=Path, default=ROOT/'out'/'regression')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    for name in ('complete.exe', 'link.cuh', 'region.cuh', 'retain.cuh'):
        shutil.copyfile(ROOT/'src'/name, args.out/name)
    env = dict(os.environ, OMP_WAIT_POLICY='PASSIVE')
    hashes = {}
    with (args.out/'summary.csv').open('x', newline='') as dst:
        w = csv.writer(dst, lineterminator='\n')
        w.writerow(['seed', 'graph', 'position', 'canonical_sha256', 'branch', 'attempts', 'total_ms', 'valid'])
        for seed in range(1, 11):
            cases = [974, 668, 971, 710, 948]
            random.Random(seed).shuffle(cases)
            d = args.out/str(seed)
            d.mkdir()
            prepare(args.graphs, cases, seed, d/'input.bin')
            maps = normalize(d/'input.bin', d/'normalized.bin')
            for graph, mapping in zip(cases, maps, strict=True):
                if hashes.setdefault(graph, mapping.digest) != mapping.digest:
                    raise ValueError(f'Inconsistent encoding for graph {graph}')
            with (d/'raw.txt').open('xb') as raw:
                subprocess.run([str((args.out/'complete.exe').resolve()), str((d/'normalized.bin').resolve())],
                               cwd=args.out, stdout=raw, check=True, env=env)
            restore(maps, d/'raw.txt', d/'tours.txt', d/'times.csv')
            check(args.graphs, cases, seed, d/'tours.txt', d/'check.csv')
            with (d/'check.csv').open() as f:
                for r in csv.DictReader(f):
                    i = int(r['graph'])
                    w.writerow([seed, i, r['position'], hashes[i], r['branch'],
                                r['attempts'], r['ms'], r['valid']])
            dst.flush()


if __name__ == '__main__':
    main()
