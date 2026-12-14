"""Lossless storage of tour logs as choices among unvisited neighbors."""
import hashlib
import lzma
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'evidence/priority'))
from prepare import cases

LOGS = ['results/complete1.txt', 'results/complete_perm.txt', 'evidence/priority/paired.txt',
        'experiments/gpu/all.txt', 'experiments/gpu/repeat.txt', 'experiments/gpu/crosscheck.txt']


def graphs(directory, index):
    if index == 2:
        for _, n, edges, perm, _, arms in cases(directory):
            for _ in arms:
                yield n, edges, perm
        return
    rng = random.Random(20261213)
    if index < 2:
        numbers = range(1, 1002)
    else:
        import csv
        with (ROOT / LOGS[index]).with_suffix('.csv').open() as f:
            numbers = [int(row['id']) for row in csv.DictReader(f)]
    previous = None
    for i in numbers:
        if previous != i:
            s = (directory / f'graph{i}.hcp').read_text()
            n = int(re.search(r'DIMENSION\s*:\s*(\d+)', s)[1])
            q = [int(x)-1 for x in s.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
            edges = list(zip(q[::2], q[1::2]))
            previous = i
        perm = list(range(n))
        if index == 1:
            rng.shuffle(perm)
            rng.shuffle(edges)
        yield n, edges, perm


def convert(directory, index, raw=None):
    # Header fields, starting vertex and variable-length neighbor ranks.
    # A rank is needed only at a fork. No decisions are inferred from the solver.
    encoding = raw is not None
    path = ROOT / 'results' / (Path(LOGS[index]).stem + '.xz')
    if encoding:
        lines = iter(raw.splitlines())
        payload = bytearray()
    else:
        import io
        source = io.BytesIO(lzma.decompress(path.read_bytes()))
        digest = source.read(32)
        output = bytearray()
    fields = [8, 8, 2, 3, 3, 3][index]
    for n, edges, perm in graphs(directory, index):
        if encoding:
            parts = next(lines).split()
            header = parts[:fields+1]
            payload.extend(b' '.join(header) + b'\n')
        else:
            header = source.readline().split()
            output.extend(b' '.join(header))
        if len(header) == fields:
            if not encoding:
                output.extend(b'\r\n')
            continue
        adj = [[] for _ in range(n)]
        for x, y in edges:
            adj[x].append(y)
            adj[y].append(x)
        inv = [0]*n
        for x, y in enumerate(perm):
            inv[y] = x
        v = inv[int(header[-1])]
        seen = bytearray(n)
        route = []
        for k in range(1, n):
            seen[v] = 1
            opts = sorted(u for u in adj[v] if not seen[u])
            rank = 0
            if len(opts) > 1:
                if encoding:
                    rank = opts.index(inv[int(parts[fields+k])])
                    if rank >= 255:
                        payload.append(255)
                        payload.extend(rank.to_bytes(4, 'little'))
                    else:
                        payload.append(rank)
                else:
                    rank = source.read(1)[0]
                    if rank == 255:
                        rank = int.from_bytes(source.read(4), 'little')
            v = opts[rank]
            if not encoding:
                route.append(str(perm[v]))
        if not encoding:
            output.extend((' ' + ' '.join(route) + '\r\n').encode())
    if encoding:
        assert next(lines, None) is None
        path.write_bytes(lzma.compress(hashlib.sha256(raw).digest() + payload))
    else:
        if source.read() or hashlib.sha256(output).digest() != digest:
            raise ValueError('Log digest mismatch for ' + LOGS[index])
        return bytes(output)


def unpack(directory, dest):
    for index, name in enumerate(LOGS):
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = convert(directory, index)
        with target.open('xb') as log:
            log.write(raw)
        print(name, len(raw), 'bytes verified', flush=True)


if __name__ == '__main__':
    unpack(Path(sys.argv[1]), Path(sys.argv[2]))

