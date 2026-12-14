"""Discover compatible short periods on a network of regional traversals."""

from dataclasses import dataclass
from math import lcm
from time import perf_counter
import numpy as np
from numba import njit
from pysat.solvers import Solver

from .search import model

# Bounded heuristic: one bit per step. The GPU handles at most 8 steps per half.
MAX_PERIOD = 16
MAX_REGIONS = 300
MAX_WALKS = 65536
SUPPORT_BITS = 13  # 4 slots per state, at most 6 * MAX_REGIONS states
SUPPORT_MASK = (1 << SUPPORT_BITS) - 1


@dataclass
class PeriodPlan:
    p: list[int]
    b: list[int]
    triples: list[list[int]]
    orbits: list[list[int]]
    p_length: int
    b_return: int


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


@njit
def candidates(arcs, length):
    """Encode closed walks by minimum state and one outgoing bit per step."""
    keys = np.empty(MAX_WALKS, np.int32)
    count = 0
    for start in range(len(arcs)):
        bits = 0
        while bits < 1 << length:
            v = start
            for j in range(length - 1, -1, -1):
                v = arcs[v, (bits >> j) & 1]
                if v <= start:
                    if v == start and j == 0:
                        if count == MAX_WALKS:
                            return None
                        keys[count] = (start << length) | bits
                        count += 1
                    # No suffix can undo an early return or a smaller vertex.
                    bits = ((bits >> j) + 1) << j
                    break
            else:
                bits += 1
    return keys[:count]


def orbit_rows(arcs, group, keys, length):
    """Reject repeated states or conflicting bits on one triple.

    Store the direction literal above the low bits identifying (tail, P/B, bit).
    The same orbit serves B when all its direction bits are complemented.
    """
    rows = []
    for key in keys.tolist():
        v = key >> length
        row, seen, state = [], set(), {}
        for j in range(length - 1, -1, -1):
            bit = (key >> j) & 1
            g = group[v]
            if v in seen or state.setdefault(g, bit) != bit:
                break
            seen.add(v)
            row.append(((2 * g + bit) << SUPPORT_BITS) | (4 * v + bit))
            v = arcs[v][bit]
        else:
            rows.append(row)
    return np.asarray(rows, np.int32).reshape(-1, length)


def constraints(primary, complementary=()):
    """Combine exact P orbits with all allowed divisors of B's return time."""
    width = max([primary.shape[1], *(row.shape[1] for row in complementary)])
    size = len(primary) + sum(map(len, complementary))
    code = np.full((width, size), -1, dtype=np.int32)
    code[: primary.shape[1], : len(primary)] = primary.T
    offset = len(primary)
    for rows in complementary:
        # Toggle both copies of the direction bit and set the B slot.
        code[: rows.shape[1], offset : offset + len(rows)] = rows.T ^ ((1 << SUPPORT_BITS) | 3)
        offset += len(rows)
    return code


def orient_sat(code, n, until, both):
    # A chosen orbit implies its triple bits. Every state must be covered.
    cover = [[] for _ in range(6 * n)]
    with Solver(name="cadical195") as sat:
        for aux, row in enumerate(code.T.tolist(), n + 1):
            if aux % 256 == 0 and perf_counter() >= until:
                return
            for item in row:
                if item < 0:
                    break
                g, bit = divmod(item >> SUPPORT_BITS, 2)
                sat.add_clause([-aux, g + 1 if bit else -g - 1])
                cover[(item & SUPPORT_MASK) // 2].append(aux)
        sat.append_formula(cover if both else cover[::2])
        values = model(sat, until)
        if values:
            return [int(x > 0) for x in values[:n]]


def _plan(arcs, group, tails, state, length, return_time):
    """Validate actual permutations, including the least common return time."""
    p, b = [[arcs[i][state[g] ^ d] for i, g in enumerate(group)] for d in (0, 1)]
    if any(len(set(perm)) != len(arcs) for perm in (p, b)):
        return
    orbits = list(cycles(p))
    if any(len(row) != length for row in orbits):
        return
    if lcm(*(len(row) for row in cycles(b))) != return_time:
        return
    return PeriodPlan(p, b, tails.tolist(), orbits, length, return_time)


def discover(net, until, gpu=False, limit=MAX_PERIOD):
    """Find the shortest uniform P length, then the least compatible B return.

    Re-solve P jointly with B instead of pinning the first P witness. No period
    is reported if enumeration overflows or the deadline interrupts a test.
    """
    if not 1 <= limit <= MAX_PERIOD:
        raise ValueError(f"Period limit must be between 1 and {MAX_PERIOD}")
    # Six ports per room bound the packed support indices and CUDA buffers.
    if not 0 < net.n <= MAX_REGIONS or net.m != 6 * net.n or perf_counter() >= until:
        return
    data = orientations(net)
    if data is None:
        return
    arcs, groups, tails = data
    adj, group = arcs.tolist(), groups.tolist()
    if gpu:
        from . import period_gpu

        enumerate_walks = period_gpu.candidates
    else:
        enumerate_walks = candidates

    # Enumerate each length only once, even when it divides several return times.
    cache = {}

    def load(length):
        if length not in cache:
            keys = enumerate_walks(arcs, length)
            if keys is None:
                return None
            cache[length] = orbit_rows(adj, group, keys, length)
        return cache[length]

    for length in range(1, limit + 1):
        if perf_counter() >= until:
            return
        if net.m % length:
            continue
        primary = load(length)
        if primary is None:
            return
        if len(primary) * length < net.m:
            continue
        if orient_sat(constraints(primary), len(tails), until, False) is not None:
            break
    else:
        return

    for k in range(1, limit + 1):
        if perf_counter() >= until:
            return
        rows = [load(j) for j in range(1, k + 1) if k % j == 0]
        if any(row is None for row in rows):
            return
        if sum(row.size for row in rows) < net.m:
            continue
        code = constraints(primary, rows)
        if gpu:
            state = period_gpu.choose(code, tails)
            if state is not None:
                plan = _plan(adj, group, tails, state, length, k)
                if plan:
                    return plan
        # GPU support propagation may leave multiple choices. Resolve them
        # exactly before moving on to a larger candidate return time.
        state = orient_sat(code, len(tails), until, True)
        if state is not None:
            return _plan(adj, group, tails, state, length, k)
