"""Compare a canonical original run with one or more canonical blind runs."""
import argparse
import csv
from pathlib import Path


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def load(directory):
    records = rows(directory/'report.csv')
    timings = rows(directory/'canonical.csv')
    if len(records) != 1001:
        raise ValueError(f'{directory} needs a full run')
    out = {}
    for pos, (r, t) in enumerate(zip(records, timings, strict=True), 1):
        graph = int(r['graph'])
        if int(t['position']) != pos or int(r.get('position', graph)) != pos:
            raise ValueError(f'Incorrect position at {pos}')
        total = float(t['total_ms'])
        parts = sum(float(t[k]) for k in ['normalize_ms', 'solve_ms', 'restore_ms'])
        if abs(total-parts) > 0.00001 or abs(total-float(r.get('ms',r.get('complete1_ms')))) > 0.00001:
            raise ValueError(f'Unexpected timing for {graph}')
        if r.get('within_15s',r.get('complete1')) != '1' or not 0 <= total <= 15000:
            raise ValueError(f'Missed graph {graph} in {directory}')
        out[graph] = t['canonical_sha256']
    if sorted(out) != list(range(1,1002)):
        raise ValueError('Incorrect graph number set')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('shuffled', type=Path, nargs='+')
    args = parser.parse_args()
    original = load(args.original)
    for directory in args.shuffled:
        other = load(directory)
        mismatches = [i for i in original if original[i] != other[i]]
        if mismatches:
            raise SystemExit(f'Canonical input mismatch for {mismatches}')
        print(directory, '1001/1001 digests match, both reports within 15s')
