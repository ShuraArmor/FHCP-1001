"""Canonicalize simple undirected graphs and undo the relabeling on solver output."""
from array import array
import csv
import hashlib
from pathlib import Path
import struct
import time
from typing import NamedTuple


class Mapping(NamedTuple):
    # igraph 1.0 returns the old vertex at each new index.
    original: array
    digest: str
    milliseconds: float


def normalize(source, destination):
    """Convert a graph stream to canonical labels, counting relabeling time."""
    try:
        import igraph as ig
    except ImportError as exc:
        raise SystemExit('Install igraph==1.0.0 to use --canonical') from exc
    if ig.__version__ != '1.0.0':
        raise SystemExit('Use igraph==1.0.0 for the tested permutation convention')
    maps = []
    with Path(source).open('rb') as inp, Path(destination).open('xb') as out:
        while header := inp.read(8):
            n, m = struct.unpack('<ii', header)
            payload = inp.read(8 * m)
            if len(payload) != 8 * m:
                raise ValueError('Truncated edge list')
            start = time.perf_counter()
            graph = ig.Graph(n, list(struct.iter_unpack('<ii', payload)), directed=False)
            if graph.vcount() != n or not graph.is_simple():
                raise ValueError('Expected a simple undirected graph')
            perm = graph.canonical_permutation()
            # Sorting fixes edge order. Undirected igraph edges have smaller ID first.
            edges = sorted(graph.permute_vertices(perm).get_edgelist())
            encoded = header + b''.join(struct.pack('<ii', a, b) for a, b in edges)
            original = array('I', perm)
            digest = hashlib.sha256(encoded).hexdigest()
            maps.append(Mapping(original, digest, 1000 * (time.perf_counter() - start)))
            out.write(encoded)
    return maps


def restore(maps, raw, destination, report):
    """Return every cycle to the incoming labels before the independent audit."""
    with Path(raw).open() as src, Path(destination).open('x') as dst, Path(report).open('x', newline='') as f:
        rows = csv.writer(f, lineterminator='\n')
        rows.writerow(['position', 'canonical_sha256', 'normalize_ms', 'solve_ms', 'restore_ms', 'total_ms'])
        for pos, item in enumerate(maps, 1):
            line = src.readline()
            start = time.perf_counter()
            fields = line.split()
            if len(fields) < 8 or int(fields[0]) != pos:
                raise ValueError(f'Missing or misplaced result at position {pos}')
            q = list(map(int, fields[8:]))
            n = len(item.original)
            if q and (len(q) != n or min(q) < 0 or max(q) >= n):
                raise ValueError(f'Invalid canonical vertex sequence at position {pos}')
            tour = ' '.join(str(item.original[v]) for v in q)
            elapsed = 1000 * (time.perf_counter() - start)
            total = item.milliseconds + float(fields[2]) + elapsed
            rows.writerow([pos, item.digest, f'{item.milliseconds:.6f}', fields[2],
                           f'{elapsed:.6f}', f'{total:.6f}'])
            fields[2] = f'{total:.6f}'
            dst.write(' '.join(fields[:8]) + (' ' + tour if q else '') + '\n')
        if src.read():
            raise ValueError('Extra solver output')
