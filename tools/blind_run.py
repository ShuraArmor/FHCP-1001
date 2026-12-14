"""Rebuild from source alone, scramble the full set, and check fresh tours."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import random
import re
import shutil
import struct
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def graph(folder, i):
    text = (folder / f'graph{i}.hcp').read_text()
    n = int(re.search(r'DIMENSION\s*:\s*(\d+)', text)[1])
    values = [int(z)-1 for z in text.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
    if len(values) % 2 or min(values) < 0 or max(values) >= n:
        raise ValueError(f'Bad input {i}')
    return n, list(zip(values[::2], values[1::2]))


def permutation(n, seed, i):
    rng = random.Random((seed << 16) + i)
    labels = list(range(n))
    rng.shuffle(labels)
    return rng, labels


def prepare(folder, order, seed, target):
    digest = hashlib.sha256()
    with target.open('xb') as f:
        for i in order:
            n, edges = graph(folder, i)
            rng, labels = permutation(n, seed, i)
            rng.shuffle(edges)
            row = bytearray(struct.pack('<ii', n, len(edges)))
            for u, v in edges:
                if rng.getrandbits(1):
                    u, v = v, u
                row.extend(struct.pack('<ii', labels[u], labels[v]))
            f.write(row)
            digest.update(row)
    return digest.hexdigest()


def check(folder, order, seed, log, dest):
    hits = valid = 0
    with log.open() as f, dest.open('x', newline='') as dst:
        w = csv.writer(dst)
        w.writerow(['position', 'graph', 'branch', 'ms', 'attempts', 'valid', 'within_15s'])
        for pos, i in enumerate(order, 1):
            num, branch, ms, tries, _, _, _, _, *q = next(f).split()
            if int(num) != pos or not 0 <= float(ms) < float('inf'):
                raise ValueError(f'Bad record at {pos}')
            if q:
                n, edges = graph(folder, i)
                _, labels = permutation(n, seed, i)
                inv = [0] * n
                for a, b in enumerate(labels):
                    inv[b] = a
                path = list(map(int, q))
                if len(path) != n or set(path) != set(range(n)):
                    raise ValueError(f'Invalid permutation for graph {i}')
                path = [inv[v] for v in path]
                E = {min(a,b)*n+max(a,b) for a,b in edges}
                if any(min(a,b)*n+max(a,b) not in E for a,b in zip(path, path[1:]+path[:1])):
                    raise ValueError(f'Invalid cycle for graph {i}')
                valid += 1
            hit = bool(q) and float(ms) <= 15000
            hits += hit
            w.writerow([pos, i, branch, ms, tries, int(bool(q)), int(hit)])
        if f.read():
            raise ValueError('Extra output')
    print('Verified', valid, 'within 15 seconds', hits, 'out of', len(order))
    if hits != len(order):
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graphs', type=Path)
    parser.add_argument('--seed', type=int, default=3651876939008592220)
    parser.add_argument('--out', type=Path, default=ROOT/'out'/'blind')
    parser.add_argument('--misses-from', type=Path,
                        help='Replay only misses from a full report made with the same seed')
    parser.add_argument('--canonical', action='store_true',
                        help='Canonicalize the graph stream with igraph 1.0.0 before solving')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    order = list(range(1, 1002))
    rng = random.Random(args.seed)
    while any(i == pos for pos, i in enumerate(order, 1)):
        rng.shuffle(order)
    if args.misses_from:
        with args.misses_from.open() as f:
            prior = list(csv.DictReader(f))
        if [int(r['graph']) for r in prior] != order:
            parser.error('Report order does not match this seed')
        order = [int(r['graph']) for r in prior if r['within_15s'] == '0']
        if not order:
            parser.error('There are no misses to replay')
        print('Separate replay of', len(order), 'previous misses')
    log = args.out/'tours.txt'
    with tempfile.TemporaryDirectory() as temp:
        build = Path(temp)/'build'
        run = Path(temp)/'run'
        build.mkdir()
        run.mkdir()
        for p in (ROOT/'src').iterdir():
            if p.suffix in ('.hpp', '.cuh') or p.name == 'complete.cpp':
                shutil.copyfile(p, build/p.name)
        cuda = Path(shutil.which('nvcc')).parent.parent
        lib = cuda/'lib'/'x64'
        subprocess.run(['g++', '-O3', '-march=native', '-DNDEBUG', '-DLIMIT_MS=5000',
                        '-fopenmp', '-std=c++17', '-Wall', '-Wextra', 'complete.cpp',
                        '-I'+str(cuda/'include'), lib/'cuda.lib', lib/'nvrtc.lib',
                        '-o', 'complete.exe'], cwd=build, check=True)
        for name in ('complete.exe', 'link.cuh', 'region.cuh', 'retain.cuh'):
            shutil.copyfile(build/name, run/name)
        source = Path(temp)/'scrambled.bin' if args.canonical else run/'graphs.bin'
        digest = prepare(args.graphs, order, args.seed, source)
        print('Input SHA-256', digest, flush=True)
        env = dict(os.environ, OMP_WAIT_POLICY='PASSIVE')
        raw = log
        if args.canonical:
            from canonical import normalize, restore
            maps = normalize(source, run/'graphs.bin')
            raw = args.out/'canonical_tours.txt'
        with raw.open('xb') as out:
            start = time.perf_counter()
            subprocess.run([run/'complete.exe'], cwd=run, stdout=out, env=env, check=True)
            elapsed = time.perf_counter() - start
    if args.canonical:
        restore(maps, raw, log, args.out/'canonical.csv')
    summary = f'seed={args.seed}\ninput_sha256={digest}\nsolver_process_seconds={elapsed:.6f}\n'
    print(summary, flush=True)
    (args.out/'run.txt').write_text(summary, encoding='ascii')
    check(args.graphs, order, args.seed, log, args.out/'report.csv')


if __name__ == '__main__':
    main()
