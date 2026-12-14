"""Incremental cycle-cover search and connectivity feedback."""

from itertools import combinations
from time import perf_counter

from pysat.card import CardEnc
from pysat.solvers import Solver

from .graph import Union


def exactly_one(lits):
    yield list(lits)
    for a, b in combinations(lits, 2):
        yield [-a, -b]


def degree_rules(f):
    top = len(f.val)
    for u, row in enumerate(f.open):
        if not row:
            continue
        choices = [e + 1 for _, e in row]
        if f.used[u] == 1 and len(row) < 10:
            yield from exactly_one(choices)
        elif f.used[u] == 0 and len(row) <= 5:
            for a, b, c in combinations(choices, 3):
                yield [-a, -b, -c]
            for i in range(len(row)):
                yield choices[:i] + choices[i + 1 :]
        else:
            target = 2 - f.used[u]
            # At least two via prefix OR witnesses, avoiding quadratic encoding.
            if target == 2:
                seen = choices[0]
                pairs = []
                for x in choices[1:]:
                    seen1, pair = top + 1, top + 2
                    top += 2
                    yield [-seen1, seen, x]
                    yield [-pair, seen]
                    yield [-pair, x]
                    pairs.append(pair)
                    seen = seen1
                yield pairs
            else:
                yield choices
            enc = CardEnc.atmost(choices, bound=target, top_id=top)
            top = max(top, enc.nv)
            yield from enc.clauses


def model(solver, until, budget=1500):
    """Keep learned clauses across conflict batches and check the soft deadline."""
    while perf_counter() < until:
        solver.conf_budget(budget)
        ok = solver.solve_limited()
        if ok is not None:
            return solver.get_model() if ok else None
    return None


def components(n, edges, selected):
    uf = Union(n)
    for e in selected:
        uf.merge(*edges[e])
    return [uf.find(u) for u in range(n)]


def pairs(f):
    """Exclude every two-path subtour before spending a bounded DFS budget."""
    if 0 in f.used or f.used.count(1) <= 4:
        return
    index = {(u, v): e for u, row in enumerate(f.open) for v, e in row}
    for e, (u, v) in enumerate(f.graph.edges):
        if not f.val[e]:
            j = index.get((f.peer[u], f.peer[v]))
            if j is not None and j > e:
                yield [-e - 1, -j - 1]


def short_loops(f, limit=5):
    if 0 in f.used:
        return
    size = f.used.count(1)
    work = 0

    def visit(a, u, path, used):
        nonlocal work
        for v, e in f.open[u]:
            work += 1
            if work > 220000:
                return
            w = f.peer[v]
            if w == a:
                if 2 * (len(path) + 1) < size:
                    yield path + [-e - 1]
            elif min(v, w) > a and v not in used and len(path) + 1 < limit:
                yield from visit(a, w, path + [-e - 1], used | {v, w})

    for a, b in enumerate(f.peer):
        if f.used[a] == 1 and a < b:
            yield from visit(a, a, [], set())
            if work > 220000:
                break


def search(f, until, name="cadical195"):
    g = f.graph
    with Solver(name=name, bootstrap_with=degree_rules(f)) as sat:
        # When two-path subtours dominate, a bounded DFS can miss hundreds
        # of them near the end of the edge list. Enumerate all pairs instead.
        short = list(pairs(f)) if f.high > 4 else []
        dense = len(short) > 0.45 * f.used.count(1)
        if dense:
            sat.append_formula(short)
            sat.set_phases([e + 1 for e, x in enumerate(f.val) if not x])
        else:
            sat.append_formula(short_loops(f))
        while (values := model(sat, until, 500 if dense else 1500)) is not None:
            chosen = f.selected + [i for i, x in enumerate(f.val) if not x and values[i] > 0]
            path = g.tour(chosen)
            if path:
                return chosen
            # A degree-two solution may contain several loops. Break each
            # closed set of choices and require an exit from every component.
            labels = components(g.n, g.edges, chosen)
            cuts = {}
            inner = {}
            for e in chosen:
                if not f.val[e]:
                    inner.setdefault(labels[g.edges[e][0]], []).append(-e - 1)
            for c in inner.values():
                sat.add_clause(c)
            for e, (u, v) in enumerate(g.edges):
                if not f.val[e] and labels[u] != labels[v]:
                    for a in (labels[u], labels[v]):
                        cuts.setdefault(a, []).append(e + 1)
            if not cuts:
                break
            for c in cuts.values():
                sat.add_clause(c)
    return None
