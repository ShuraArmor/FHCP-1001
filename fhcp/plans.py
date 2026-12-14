"""Execution schedules for the two boundary dynamic programs."""

import heapq
from random import Random
import numpy as np


def sequence(g):
    """Pick a narrow vertex order. A slot lives until its final incident edge."""
    n = g.n
    degree = [len(row) for row in g.adj]
    start = min(range(n), key=degree.__getitem__)
    bfs = [start]
    seen = {start}
    for u in bfs:
        for v, _ in sorted(g.adj[u], key=lambda pair: (degree[pair[0]], pair[0])):
            if v not in seen:
                bfs.append(v)
                seen.add(v)
    if len(bfs) != n:
        return None

    def cost(order):
        active = set()
        done = set()
        width = area = 0
        for u in order:
            active.discard(u)
            done.add(u)
            for v, _ in g.adj[u]:
                if v not in done:
                    active.add(v)
            width = max(width, len(active))
            if width > 14:
                return 15, 0
            area += len(active)
        return width, area

    score, order = min(((cost(p), p) for p in (range(n), bfs, bfs[::-1])), key=lambda x: x[0])
    if score[0] > 14:
        return None
    pos = [0] * n
    for i, u in enumerate(order):
        pos[u] = i
    slots, free = {}, list(range(14))
    events, ids = [], []
    visited = mask = 0
    for u in order:
        for _, v, e in sorted((pos[v], v, e) for v, e in g.adj[u] if pos[u] < pos[v]):
            for w in (u, v):
                if w not in slots:
                    if not free:
                        return None
                    slots[w] = free.pop()
                    mask |= 1 << slots[w]
                    visited += 1
                degree[w] -= 1
            events.append((slots[u], slots[v], degree[u], degree[v], mask if visited == n else -1))
            ids.append(e)
            for w in (u, v):
                if degree[w] == 0:
                    free.append(slots.pop(w))
                    mask ^= 1 << free[-1]
    return np.asarray(events, dtype=np.int32), ids


def region_plan(f, seed=0):
    """Eliminate low-width vertices and schedule disjoint joins by height.

    Each operation stores two child indices, the slot to forget, remaining
    vertex count, execution level and total number forgotten. At level zero,
    the first two columns are endpoints and the fourth marks a forced edge.
    """
    verts = [v for v, x in enumerate(f.used) if x < 2]
    n = len(verts)
    idx = {v: i for i, v in enumerate(verts)}
    links = [(idx[u], idx[f.peer[u]], -1) for u in verts if f.used[u] and u < f.peer[u]]
    links.extend((idx[u], idx[v], e) for e, (u, v) in enumerate(f.graph.edges) if not f.val[e])
    if not links:
        return None
    adj = [set() for _ in verts]
    for a, b, e in links:
        adj[a].add(b)
        adj[b].add(a)
    heap = []
    rng = Random(seed)

    def offer(v):
        row = adj[v]
        if len(row) > 9:
            return
        missing = 0 if seed == 1 else sum(b not in adj[a] for a in row for b in row if a < b)
        score = len(row) + 40 * missing if seed == 2 else 64 * len(row) + missing
        heapq.heappush(heap, (score, rng.randrange(8192) if seed else 0, v))

    pos = [-1] * n
    order, scope = [], [None] * n
    for v in range(n):
        offer(v)
    while heap:
        score, _, v = heapq.heappop(heap)
        if pos[v] != -1 or len(adj[v]) > 9 or (seed != 2 and len(adj[v]) > score // 64):
            continue
        pos[v] = len(order)
        order.append(v)
        row = scope[v] = sorted(adj[v])
        for u in row:
            adj[u].discard(v)
            adj[u].update(row)
            adj[u].discard(u)
            offer(u)
    if len(order) != n:
        return None
    slot = [-1] * n
    for v in reversed(order):
        busy = {slot[u] for u in scope[v]}
        slot[v] = next(i for i in range(10) if i not in busy)
    pool = [[] for _ in range(n)]
    ops = []
    for a, b, e in links:
        if pos[a] > pos[b]:
            a, b = b, a
        pool[a].append(len(ops))
        ops.append((slot[a], slot[b], -1, int(e < 0), 0, 0))
    roots = 0
    for v in order:
        ps = sorted(pool[v], key=lambda i: (ops[i][4], i))
        if not ps:
            return None
        if len(ps) == 1:
            ps.append(-1)
        cur = ps[0]
        for j, b in enumerate(ps[1:], 2):
            lost = ops[cur][5] + (ops[b][5] if b >= 0 else 0)
            height = max(ops[cur][4], ops[b][4] if b >= 0 else 0) + 1
            final = j == len(ps)
            ops.append((cur, b, slot[v] if final else -1, n - lost, height, lost + int(final)))
            cur = len(ops) - 1
        if scope[v]:
            pool[min(scope[v], key=pos.__getitem__)].append(cur)
        else:
            roots += 1
    if roots != 1:
        return None
    ops = np.asarray(ops, dtype=np.int32)
    ids = np.argsort(ops[:, 4], kind="stable").astype(np.int32)
    return links, ops, ids, np.bincount(ops[:, 4])
