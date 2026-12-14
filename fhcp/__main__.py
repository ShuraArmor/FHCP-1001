"""Solve one FHCP file or a directory and write one-based cycles as JSON Lines."""

import argparse
from contextlib import nullcontext
import json
import random
import sys
import warnings
from pathlib import Path
from time import perf_counter
from .graph import Graph
from .solver import Solver


def scramble(g, seed):
    rng = random.Random(seed)
    perm = list(range(g.n))
    rng.shuffle(perm)
    inverse = [0] * g.n
    for i, j in enumerate(perm):
        inverse[j] = i
    edges = [(perm[u], perm[v]) if rng.getrandbits(1) else (perm[v], perm[u]) for u, v in g.edges]
    rng.shuffle(edges)
    return Graph(g.n, edges), inverse


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    p.add_argument("--seconds", type=float, default=90, help="soft search budget per graph")
    p.add_argument("--out", type=Path)
    p.add_argument("--ids", nargs="+", type=int)
    p.add_argument("--scramble", type=int)
    p.add_argument(
        "--canonical", action="store_true", help="normalize vertex and edge order before solving"
    )
    args = p.parse_args()
    if not 0 < args.seconds < float("inf"):
        p.error("Provide a positive, finite budget")
    folder = args.input
    if args.ids and len(set(args.ids)) != len(args.ids):
        p.error("Duplicate graph IDs")
    if args.ids and not folder.is_dir():
        p.error("--ids requires an input directory")
    files = [folder]
    if folder.is_dir():
        files = (
            [folder / f"graph{i}.hcp" for i in args.ids]
            if args.ids
            else sorted(folder.glob("*.hcp"), key=lambda x: (len(x.name), x.name))
        )
    if not files:
        p.error("No .hcp files found")
    if args.scramble is not None:
        random.Random(args.scramble).shuffle(files)
    if args.out and (
        args.out.suffix.lower() == ".hcp"
        or args.out.resolve() in {file.resolve() for file in files}
    ):
        p.error("Choose a result path separate from the input graphs")
    if (
        args.out
        and args.out.exists()
        and any(file.exists() and args.out.samefile(file) for file in files)
    ):
        p.error("Output would overwrite input")
    warnings.filterwarnings("ignore", message=".*Grid size .*low occupancy.*")
    engine = Solver(args.device)
    output = args.out.open("w", encoding="utf8") if args.out else nullcontext(sys.stdout)
    with output as out:
        solved = 0
        for file in files:
            original = g = Graph.read(file)
            if args.scramble is not None:
                g, inverse = scramble(g, args.scramble)
            start = perf_counter()
            if args.canonical:
                g, order = g.canonical()
            path = engine.solve(g, args.seconds)
            if path and args.canonical:
                path = [order[v] for v in path]
            elapsed = perf_counter() - start
            if path and args.scramble is not None:
                path = [inverse[v] for v in path]
            if path:
                if not original.verify(path):
                    raise RuntimeError(f"Invalid result for {file}")
                solved += 1
            record = dict(
                file=file.name,
                device=engine.device,
                seed=args.scramble,
                branch=engine.branch,
                seconds=round(elapsed, 6),
                status="solved" if path else "unknown",
                cycle=[v + 1 for v in path] if path else None,
            )
            if engine.periods:
                record["periods"] = engine.periods
            if args.canonical:
                record["canonical"] = True
            print(json.dumps(record, separators=(",", ":")), file=out, flush=True)
            if args.out:
                print(file.name, record["status"], engine.branch, round(elapsed, 3), flush=True)
    print(f"{solved}/{len(files)} verified", file=sys.stderr)
    return int(solved != len(files))


if __name__ == "__main__":
    sys.exit(main())
