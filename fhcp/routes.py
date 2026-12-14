"""Enumerate local paths, then coordinate their incoming and outgoing ports."""

from itertools import combinations
from time import perf_counter
from pysat.solvers import Solver
from .search import exactly_one, model


def local_paths(f, vertices, high):
    busy = set()
    paths = []
    cost = 0

    def walk(start, u, edges):
        nonlocal cost
        cost += 1
        if cost > 6000:
            return
        if len(busy) == len(vertices):
            if u in high and start < u:
                paths.append((start, u, edges))
            return
        for v, e in f.open[u]:
            if v in busy or (u in high and len(f.open[v]) > 2):
                continue
            w = f.peer[v]
            busy.update((v, w))
            walk(start, w, edges + [e])
            busy.difference_update((v, w))

    for u in high:
        busy.update((u, f.peer[u]))
        walk(u, f.peer[u], [])
        busy.clear()
    if (
        cost <= 6000
        and len(paths) * 2 == len(high)
        and {v for a, b, _ in paths for v in (a, b)} == high
    ):
        return paths


def rooms(f):
    """A low endpoint consumes one high endpoint. A surplus of two high
    endpoints leaves exactly two external ports for a local traversal.
    """
    if 0 in f.used:
        return None
    seen, side, groups = set(), {}, []
    for root, d in enumerate(f.used):
        if d != 1 or root in seen:
            continue
        q = [root]
        seen.add(root)
        ok = True
        high = set()
        for u in q:
            if len(f.open[u]) > 2:
                high.add(u)
            for v, edge in [(f.peer[u], -1)] + f.open[u]:
                if edge >= 0:
                    if u in high and len(f.open[v]) > 2:
                        continue
                    if u not in high and len(f.open[v]) == 2:
                        ok = False
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        paths = None
        if ok and 4 <= len(q) <= 36 and 2 * len(high) - len(q) == 2:
            paths = local_paths(f, q, high)
        if paths:
            groups.append(paths)
        else:
            for u in q:
                if u < f.peer[u]:
                    groups.append([(u, f.peer[u], [])])
    if len(groups) < 3 or all(len(g) == 1 for g in groups):
        return None
    for root in sorted(seen):
        if root not in side:
            side[root] = 0
            q = [root]
            for u in q:
                for v, _ in [(f.peer[u], -1)] + f.open[u]:
                    if v not in side:
                        side[v] = 1 - side[u]
                        q.append(v)
                    if side[u] == side[v]:
                        return None
    code, inside, blocks, owner = {}, [], [], []
    for i, paths in enumerate(groups):
        block = []
        for a, b, edges in paths:
            if side[a] == side[b]:
                return None
            code[a] = code[b] = len(inside)
            block.append(len(inside))
            inside.append(edges)
            owner.append(i)
        blocks.append(block)
    links = {}
    for u in code:
        if side[u] == 0:
            for v, e in f.open[u]:
                if v in code and owner[code[u]] != owner[code[v]]:
                    links[code[u], code[v]] = e
    return Network(blocks, links), inside


class Network:
    def __init__(self, blocks, links):
        self.blocks = blocks
        self.links = links
        self.n = len(blocks)
        self.m = sum(map(len, blocks))
        self.adj = [[[] for _ in range(self.m)] for d in range(2)]
        for u, v in links:
            self.adj[0][u].append(v)
            self.adj[1][v].append(u)

    def clauses(self):
        for row in self.blocks:
            yield from exactly_one([x + 1 for x in row])
        # Every selected route needs both a predecessor and a successor.
        for d in range(2):
            for u, row in enumerate(self.adj[d]):
                yield [-u - 1] + [v + 1 for v in row]
        seen = set()
        for u in range(self.m):
            if (u, 0) in seen:
                continue
            q = [(u, 0)]
            seen.add(q[0])
            for v, d in q:
                for w in self.adj[d][v]:
                    if (w, 1 - d) not in seen:
                        seen.add((w, 1 - d))
                        q.append((w, 1 - d))
            if len(q) <= 8:
                lits = [(-v - 1 if d else v + 1) for v, d in q]
                k = sum(d for v, d in q)
                for clause in combinations(lits, k + 1):
                    yield [-x for x in clause]
                for clause in combinations(lits, len(q) - k + 1):
                    yield list(clause)

    def follow(self, chosen, until):
        """Try every feasible successor until one tour closes or time expires."""
        # Propagate unique predecessors/successors before branching on a path.
        out, back = [{u: set(rows[u]) & chosen for u in chosen} for rows in self.adj]
        todo = [(u, d) for d, adj in enumerate((out, back)) for u in chosen if len(adj[u]) == 1]
        while todo:
            u, d = todo.pop()
            a, b = (back, out) if d else (out, back)
            if not a[u]:
                return
            v = next(iter(a[u]))
            for w in b[v] - {u}:
                a[w].discard(v)
                if not a[w]:
                    return
                if len(a[w]) == 1:
                    todo.append((w, d))
            b[v] = {u}
        start = min(chosen, key=lambda x: len(out[x]))
        path, used = [start], {start}
        stack = [iter(out[start])]
        while perf_counter() < until:
            if len(path) == len(chosen) and start in out[path[-1]]:
                return path
            v = next(stack[-1], None)
            if v is None:
                stack.pop()
                used.remove(path.pop())
                if not path:
                    break
            elif v not in used:
                path.append(v)
                used.add(v)
                stack.append(iter(out[v]))

    def solve(self, until, extra=(), name="cadical195", rules=None):
        with Solver(name=name, bootstrap_with=rules or self.clauses()) as sat:
            sat.append_formula(extra)
            while (values := model(sat, until)) is not None:
                chosen = {x for x in range(self.m) if values[x] > 0}
                if path := self.follow(chosen, until):
                    return path
                if perf_counter() >= until:
                    return None
                remaining = chosen.copy()
                while remaining:
                    q = [remaining.pop()]
                    for u in q:
                        for v in self.adj[0][u] + self.adj[1][u]:
                            if v in remaining:
                                remaining.remove(v)
                                q.append(v)
                    if len(q) == self.n:
                        sat.add_clause([-x - 1 for x in q])
                    else:
                        for d in range(2):
                            outside = {v + 1 for u in q for v in self.adj[d][u] if v not in chosen}
                            sat.add_clause([-q[0] - 1] + sorted(outside))

    def restore(self, f, inside, path):
        if path and len(path) == self.n:
            selected = f.selected.copy()
            for u, v in zip(path, path[1:] + path[:1]):
                if (u, v) not in self.links:
                    return None
                selected.extend(inside[u])
                selected.append(self.links[u, v])
            if f.graph.tour(selected):
                return selected
