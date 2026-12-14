"""Contract four-port switches, coordinate districts and reconnect the loops."""

from collections import defaultdict
from pysat.solvers import Solver
from .graph import Union
from .search import exactly_one, model


def switches(f):
    owner = list(range(f.graph.n))
    occupied = set()
    squares = []
    for a, row in enumerate(f.open):
        if a in occupied or f.used[a] != 1 or len(row) != 2:
            continue
        (b, ab), (d, da) = row
        if b == d or b in occupied or d in occupied:
            continue
        for c, bc in f.open[b]:
            if c in occupied or c in (a, d):
                continue
            cd = next((e for v, e in f.open[c] if v == d), None)
            if cd is not None:
                squares.append((a, b, c, d, ab, bc, cd, da))
                occupied.update((a, b, c, d))
                owner[b] = owner[c] = owner[d] = a
                break
    if not squares:
        return
    wires = [(u, v, -1) for u, v in enumerate(f.peer) if f.used[u] == 1 and u < v]
    wires.extend(
        (u, v, e) for e, (u, v) in enumerate(f.graph.edges) if not f.val[e] and owner[u] != owner[v]
    )
    adj = defaultdict(list)
    port = {}
    for i, (u, v, e) in enumerate(wires, 1):
        a, b = owner[u], owner[v]
        if a == b:
            return
        adj[a].append((b, i))
        adj[b].append((a, i))
        port[u] = port[v] = i
    eq = {v: [-i for _, i in row] for v, row in adj.items() if v not in occupied}
    if not occupied <= port.keys():
        return
    for a, b, c, d, *_ in squares:
        if len(adj[a]) != 4:
            return
        eq[a] = [-port[b], port[c], -port[d]]
    if any(len(row) != 3 for row in eq.values()):
        return
    return Switches(f, adj, eq, squares, wires, port)


class Switches:
    def __init__(self, f, adj, eq, squares, wires, port):
        self.f, self.adj, self.eq = f, adj, eq
        self.squares, self.wires, self.port = squares, wires, port
        self.locked = {i for i, (_, _, e) in enumerate(wires, 1) if e < 0}

    def expand(self, take):
        """Flip a square's pairing exactly when it joins two distinct loops."""
        g = self.f.graph
        chosen = set(self.f.selected)
        chosen.update(self.wires[i - 1][2] for i in take - self.locked)
        live = []
        for q in self.squares:
            a, b, c, d, ab, bc, cd, da = q
            if self.port[c] in take:
                chosen.update((ab, cd))
                live.append(q)
            elif self.port[b] in take:
                chosen.update((da, cd, bc))
            else:
                chosen.update((ab, bc, cd))
        uf = Union(g.n)
        for e in chosen:
            uf.merge(*g.edges[e])
        for a, b, c, d, ab, bc, cd, da in live:
            if uf.find(a) != uf.find(c):
                chosen.difference_update((ab, cd))
                chosen.update((bc, da))
                uf.merge(a, c)
        if g.tour(chosen):
            return list(chosen)

    def districts(self):
        uf = Union(self.f.graph.n)

        def visit(start, v, prev, path):
            linked = False
            for u, e in self.adj[v]:
                if e == prev:
                    continue
                if u == start or (
                    len(path) < 6 and u > start and u not in path and visit(start, u, e, path | {u})
                ):
                    uf.merge(u, v)
                    linked = True
            return linked

        groups = defaultdict(set)
        for v in self.adj:
            visit(v, v, None, {v})
        for v in self.adj:
            groups[uf.find(v)].add(v)
        cores = [group for group in groups.values() if len(group) >= 48]
        if not 2 <= len(cores) <= 128:
            return
        fixed = set.union(*cores)
        areas = []
        unused = set(self.adj)
        for core in cores:
            # Up to ten unit flows isolate this dense core from the others.
            flow = defaultdict(int)
            for _ in range(11):
                q = list(core)
                back = dict.fromkeys(core)
                end = None
                for v in q:
                    for u, e in self.adj[v]:
                        if u in back or flow[e] == (1 if v < u else -1):
                            continue
                        back[u] = v, e
                        q.append(u)
                        if u in fixed:
                            end = u
                            break
                    if end is not None:
                        break
                if end is None:
                    break
                while back[end] is not None:
                    v, e = back[end]
                    flow[e] += 1 if v < end else -1
                    end = v
            else:
                return
            area = set(q)
            if not area <= unused:
                return
            areas.append(area)
            unused -= area
        while unused:
            q = [unused.pop()]
            for v in q:
                for u, e in self.adj[v]:
                    if u in unused:
                        unused.remove(u)
                        q.append(u)
            areas.append(set(q))
        return areas

    def cuts(self, area, take):
        remaining = area.copy()
        while remaining:
            q = [remaining.pop()]
            closed = True
            for v in q:
                for u, e in self.adj[v]:
                    if e in take:
                        if u not in area:
                            closed = False
                        elif u in remaining:
                            remaining.remove(u)
                            q.append(u)
            if closed and len(q) < len(self.adj):
                inside = set(q)
                yield [e for v in q for u, e in self.adj[v] if u not in inside]

    def options(self, area, until, whole=False):
        """Keep a representative per boundary choice, rejecting trapped loops."""
        border = {e for v in area for u, e in self.adj[v] if u not in area}
        if not whole and not 2 <= len(border) <= 9:
            return
        ids = sorted({e for v in area for _, e in self.adj[v]})
        ix = {e: i for i, e in enumerate(ids, 1)}
        with Solver(name="cadical195") as sat:
            for v in sorted(area):
                sat.append_formula(exactly_one([ix[x] if x > 0 else -ix[-x] for x in self.eq[v]]))
            for e in self.locked.intersection(ids):
                sat.add_clause([ix[e]])
            while (values := model(sat, until)) is not None:
                take = {e for e in ids if values[ix[e] - 1] > 0}
                cuts = list(self.cuts(area, take))
                if cuts:
                    for cut in cuts:
                        sat.add_clause([ix[e] for e in cut])
                else:
                    yield take, border
                    if whole:
                        break
                    sat.add_clause([-ix[e] if e in take else ix[e] for e in border])

    def solve(self, until):
        areas = self.districts()
        if areas:
            idx = len(self.wires)
            choices = {}
            with Solver(name="g4") as sat:
                for area in areas:
                    options = []
                    for take, border in self.options(area, until):
                        idx += 1
                        choices[idx] = take
                        options.append(idx)
                        for e in border:
                            sat.add_clause([-idx, e if e in take else -e])
                    if not options:
                        break
                    sat.append_formula(exactly_one(options))
                else:
                    while (values := model(sat, until)) is not None:
                        picked = [i for i in choices if values[i - 1] > 0]
                        take = set.union(*(choices[i] for i in picked))
                        cuts = list(self.cuts(set(self.adj), take))
                        if not cuts:
                            return self.expand(take)
                        for cut in cuts:
                            sat.add_clause(
                                [i for i, row in choices.items() if not row.isdisjoint(cut)]
                            )
        for take, _ in self.options(set(self.adj), until, True):
            return self.expand(take)
