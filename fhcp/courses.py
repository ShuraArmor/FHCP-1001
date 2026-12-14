"""Alternating triples, complementary permutations and period covers."""

from time import perf_counter
import numpy as np
from numba import njit
from pysat.solvers import Solver
from .search import model


def orientations(net):
    """Each alternating six-cycle contributes a triple with one direction bit."""
    group = [-1] * net.m
    sign = [0] * net.m
    triples = []
    out, back = net.adj
    if any(len(row) != 2 for rows in net.adj for row in rows):
        return
    for u in range(net.m):
        if group[u] >= 0:
            continue
        t = [u]
        group[u] = len(triples)
        for v in t:
            w = out[v][sign[v]]
            a, b = back[w]
            x = b if a == v else a
            if x == u:
                break
            if group[x] >= 0:
                return
            group[x] = len(triples)
            sign[x] = int(out[x][0] == w)
            t.append(x)
        if len(t) != 3:
            return
        triples.append(t)
    arcs = [[out[i][sign[i]], out[i][1 - sign[i]]] for i in range(net.m)]
    for i, row in enumerate(back):
        arcs[i].extend(2 * j + int(arcs[j][1] == i) for j in row)
    return np.array(arcs, np.int32), np.array(group, np.int32), np.array(triples, np.int32)


@njit
def candidates(arcs):
    keys = []
    for block in range(2 * len(arcs)):
        d, start = divmod(block, len(arcs))
        k = 14 if d else 10
        for bits in range(1 << k):
            v = start
            for t in range(k):
                v = arcs[v, ((bits >> (k - t - 1)) & 1) ^ d]
                if v <= start:
                    if v == start and k % (t + 1) == 0 and bits % (1 << (k - t - 1)) == 0:
                        keys.append((block << 14) | bits)
                    break
            if len(keys) >= 1000000:
                return keys
    return keys


def incidence(arcs, group, keys):
    """Pack each orbit step as a direction literal and a 13-bit support index.

    The low field selects a tail, a period (10 or 14), and a bit value.
    Padding -1 terminates shorter orbits. CPU and GPU read the same records.
    """
    rows = []
    for key in keys:
        item = int(key)
        d, start = divmod(item >> 14, len(arcs))
        v = start
        k = 14 if d else 10
        row, seen, state = [], set(), {}
        for j in range(k - 1, -1, -1):
            bit = (item >> j) & 1
            g = int(group[v])
            if v in seen or state.setdefault(g, bit) != bit:
                break
            row.append(((2 * g + bit) << 13) | (4 * v + 2 * d + bit))
            seen.add(v)
            v = int(arcs[v, bit ^ d])
            if v == start:
                if k % len(row) == 0:
                    rows.append(row + [-1] * (14 - len(row)))
                break
    return np.array(rows, np.int32).reshape((-1, 14)).T.copy()


def orient_sat(code, n, until):
    cover = [[] for _ in range(6 * n)]
    with Solver(name="g4") as sat:
        for aux, row in enumerate(code.T.tolist(), n + 1):
            for item in row:
                if item < 0:
                    break
                g, b = divmod(item >> 13, 2)
                sat.add_clause([-aux, g + 1 if b else -g - 1])
                cover[(item & 8191) // 2].append(aux)
        sat.append_formula(cover)
        values = model(sat, until)
        if values:
            return [int(x > 0) for x in values[:n]]


def permutations(net, until, gpu):
    data = orientations(net)
    if not data:
        return
    arcs, group, tails = data
    state = None
    if gpu:
        from . import period_gpu

        keys = period_gpu.candidates(arcs)
        code = incidence(arcs, group, keys)
        if code.size:
            state = period_gpu.choose(code, tails)
    else:
        code = incidence(arcs, group, candidates(arcs))
    if not state:
        state = orient_sat(code, len(tails), until)
    if not state:
        return
    p, b = [[int(arcs[i, state[g] ^ d]) for i, g in enumerate(group)] for d in (0, 1)]
    for perm, k in ((p, 10), (b, 14)):
        for i in range(net.m):
            u = i
            for _ in range(k):
                u = perm[u]
            if u != i:
                return
    return p, b, tails.tolist()


def cycles(p):
    seen = set()
    for u in range(len(p)):
        if u not in seen:
            cycle = []
            while u not in seen:
                seen.add(u)
                cycle.append(u)
                u = p[u]
            yield cycle


def join(net, p, b, triples, periods, until):
    # A switch replaces three outgoing links, joining three periods.
    ix = {x: i for i, row in enumerate(periods) for x in row}
    bits = [sum(1 << g for g in {x // 6 for x in row}) for row in periods]
    links = [[] for _ in periods]
    for tri in triples:
        a, c, d = [ix[x] for x in tri]
        mask = bits[a] | bits[c] | bits[d]
        if mask.bit_count() == 30:
            for i in (a, c, d):
                links[i].append((tri, (1 << a) | (1 << c) | (1 << d), mask))
    start = min(net.blocks, key=lambda row: sum(len(links[ix[x]]) for x in row))
    succ, seen = p.copy(), set()

    def visit(selected, busy):
        if selected in seen or len(seen) > 200000 or perf_counter() >= until:
            return
        seen.add(selected)
        if busy.bit_count() == net.n:
            u = periods[(selected & -selected).bit_length() - 1][0]
            path = [u]
            while succ[path[-1]] != u and len(path) < net.n:
                path.append(succ[path[-1]])
            if len(path) == net.n and succ[path[-1]] == u:
                return path
            return
        rest = selected
        while rest:
            i = (rest & -rest).bit_length() - 1
            rest &= rest - 1
            for tri, add, mask in links[i]:
                if busy & mask != bits[i]:
                    continue
                for x in tri:
                    succ[x] = b[x]
                if answer := visit(selected | add, busy | mask):
                    return answer
                for x in tri:
                    succ[x] = p[x]

    for x in start:
        i = ix[x]
        if bits[i].bit_count() == 10:
            if path := visit(1 << i, bits[i]):
                return path


def flexible(net, p, triples, periods, until):
    """Rank subsets of regions that may break away from a full period cover."""
    part = [-1] * net.m
    components = []
    options = [[] for _ in range(net.n)]
    for row in periods:
        groups = {v // 6 for v in row}
        if len(groups) == 10:
            for i in groups:
                options[i].append((groups, row))
    for i in range(net.m):
        if part[i] >= 0:
            continue
        q = [i]
        part[i] = len(components)
        for u in q:
            for v in [p[u], *net.blocks[u // 6]]:
                if part[v] < 0:
                    part[v] = part[i]
                    q.append(v)
        if len(q) > 120:
            return
        components.append({v // 6 for v in q})
    h = len(components)
    if h > 15:
        return

    def covers(groups):
        if not groups:
            yield []
            return
        for take, row in options[min(groups)]:
            if take <= groups:
                for tail in covers(groups - take):
                    yield row + tail

    modes = [list(covers(groups)) for groups in components]
    ranks = []
    borders = [sum(1 << i for i in {part[x] for x in tri}) for tri in triples]
    for mask in range(1, 1 << h):
        size = sum(len(group) for i, group in enumerate(components) if (mask >> i) & 1)
        touched = inside = links = 0
        for nb in borders:
            if (nb & mask).bit_count() >= 2:
                touched |= nb & mask
                inside += int((nb & ~mask) == 0)
                links += 1
        if touched == mask:
            score = (
                10000 * abs(2 * size - net.n)
                + 1000 * abs(2 * mask.bit_count() - h)
                - 2 * inside
                - links
            )
            ranks.append((score, mask))
    rules = list(net.clauses())
    for _, mask in sorted(ranks):
        if perf_counter() >= until:
            break
        extra = [[-i - 1, p[i] + 1] for i in range(net.m) if not ((mask >> part[i]) & 1)]
        for j, rows in enumerate(modes):
            if (mask >> j) & 1:
                extra.extend([-v - 1 for v in row] for row in rows)
        if path := net.solve(min(until, perf_counter() + 1.5), extra, rules=rules):
            return path


def courses(net, until, gpu):
    if net.n > 300 or net.n % 10:
        return
    data = permutations(net, until, gpu)
    if not data:
        return
    p, b, triples = data
    periods = list(cycles(p))
    if not all(len(row) == 10 for row in periods):
        return
    if (net.n // 10) % 2:
        if path := join(net, p, b, triples, periods, until):
            return path
    return flexible(net, p, triples, periods, until)
