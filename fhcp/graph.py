"""Undirected graphs, degree propagation, and exact series-cut decomposition."""

from collections import defaultdict
from pathlib import Path
import re


class Graph:
    def __init__(self, n, edges):
        if n < 3:
            raise ValueError("A simple Hamiltonian cycle requires at least three vertices")
        self.n = n
        self.edges = list(edges)
        self.adj = [[] for _ in range(n)]
        for e, (a, b) in enumerate(self.edges):
            if a == b or min(a, b) < 0 or max(a, b) >= n:
                raise ValueError("Expected distinct, in-range endpoints")
            self.adj[a].append((b, e))
            self.adj[b].append((a, e))

    @classmethod
    def read(cls, path):
        s = Path(path).read_text()
        n = int(re.search(r"DIMENSION\s*:\s*(\d+)", s)[1])
        raw = s.split("EDGE_DATA_SECTION", 1)[1].split("-1", 1)[0].split()
        vals = iter(int(x) - 1 for x in raw)
        return cls(n, zip(vals, vals, strict=True))

    def canonical(self):
        """Return a label-independent input and the map back to this graph."""
        import igraph as ig

        if ig.__version__ != "1.0.0":
            raise RuntimeError("Use igraph 1.0.0 for its new-to-old permutation convention")
        graph = ig.Graph(self.n, self.edges, directed=False)
        if not graph.is_simple():
            raise ValueError("Canonical mode requires a simple graph")
        original = graph.canonical_permutation()
        edges = sorted(graph.permute_vertices(original).get_edgelist())
        return Graph(self.n, edges), original

    def verify(self, path):
        if not path or len(path) != self.n or set(path) != set(range(self.n)):
            return False
        return all(any(v == w for w, _ in self.adj[u]) for u, v in zip(path, path[1:] + path[:1]))

    def tour(self, selected):
        """Trace the selected edges. Returning to zero early exposes a subtour."""
        if len(selected) != self.n:
            return None
        adj = [[] for _ in range(self.n)]
        for e in selected:
            u, v = self.edges[e]
            adj[u].append(v)
            adj[v].append(u)
        if any(len(a) != 2 for a in adj):
            return None
        u, last = 0, -1
        path = []
        for _ in range(self.n):
            path.append(u)
            a, b = adj[u]
            last, u = u, b if a == last else a
            if u == 0:
                return path if len(path) == self.n else None
        return None


class Field:
    """Each forced path exposes two peers. Minus one excludes an edge."""

    def __init__(self, graph, banned=()):
        self.graph = graph
        n = graph.n
        self.used = used = [0] * n
        self.peer = peer = list(range(n))
        self.val = val = [0] * len(graph.edges)
        self.selected = take = []
        free = list(map(len, graph.adj))
        todo = [i for i, d in enumerate(free) if d <= 2]
        self.valid = False
        for e in banned:
            if val[e]:
                continue
            val[e] = -1
            for u in graph.edges[e]:
                free[u] -= 1
                todo.append(u)
        while todo:
            a = todo.pop()
            if used[a] > 2 or used[a] + free[a] < 2:
                return
            if not free[a] or (used[a] < 2 and used[a] + free[a] > 2):
                continue
            mark = -1 if used[a] == 2 else 1
            for b, e in graph.adj[a]:
                if val[e]:
                    continue
                val[e] = mark
                free[a] -= 1
                free[b] -= 1
                todo.append(b)
                if mark < 0:
                    continue
                if used[b] >= 2:
                    return
                take.append(e)
                used[a] += 1
                used[b] += 1
                # Joining a-b leaves the two remote ends exposed. Forbid
                # their direct link until it can close the whole graph.
                x, y = peer[a], peer[b]
                if x == b:
                    if len(take) != n:
                        return
                    continue
                peer[x], peer[y] = y, x
                if len(take) < n - 1:
                    if free[x] > free[y]:
                        x, y = y, x
                    for w, h in graph.adj[x]:
                        if w == y and not val[h]:
                            val[h] = -1
                            free[x] -= 1
                            free[y] -= 1
                            todo.extend((x, y))
        self.valid = True
        self.open = [[(w, e) for w, e in row if not val[e]] for row in graph.adj]
        self.high = max(map(len, self.open), default=0)

    def hub_trial(self):
        """Test a reversible bias on a fresh field. Keep the original unchanged."""
        banned = []
        for v, row in enumerate(self.graph.adj):
            if len(row) < 100:
                continue
            hood = {w for w, _ in row}
            remove = [
                e for w, e in self.open[v] if all(u == v or u in hood for u, _ in self.graph.adj[w])
            ]
            if len(remove) <= len(self.open[v]) + self.used[v] - 2:
                banned.extend(remove)
        return Field(self.graph, banned) if banned else None


class Union:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, i):
        p = self.p
        while p[i] != i:
            p[i] = p[p[i]]
            i = p[i]
        return i

    def merge(self, i, j):
        self.p[self.find(i)] = self.find(j)


def decompose(g):
    """Every non-tree edge gets a distinct bit. Equal cycle incidence
    vectors identify edges that belong to a two-edge cut together.
    """
    n = g.n
    # A DFS tree places every non-tree edge between ancestor and descendant.
    # XOR the bits up the tree to identify the fundamental cycles of each edge.
    parent = [-1] * n
    parent[0] = -2
    depth = [0] * n
    order = [0]
    stack = [(0, iter(g.adj[0]))]
    while stack:
        u, it = stack[-1]
        for v, e in it:
            if parent[v] == -1:
                parent[v] = e
                depth[v] = depth[u] + 1
                order.append(v)
                stack.append((v, iter(g.adj[v])))
                break
        else:
            stack.pop()
    if len(order) != n:
        return None
    tree = set(parent)
    if (len(g.edges) - n + 1) * len(g.edges) > 400_000_000:
        return None
    code = [0] * len(g.edges)
    acc = [0] * n
    bit = 1
    for e, (u, v) in enumerate(g.edges):
        if e not in tree:
            code[e] = bit
            acc[u] ^= bit
            acc[v] ^= bit
            bit <<= 1
    for v in reversed(order[1:]):
        e = parent[v]
        u, w = g.edges[e]
        code[e] = acc[v]
        acc[u ^ w ^ v] ^= acc[v]
    if not all(code):
        return None
    classes = defaultdict(list)
    for e, k in enumerate(code):
        classes[k].append(e)
    required, virtual, ordinary = [], [], []
    uf = Union(n)
    for group in classes.values():
        if len(group) == 1:
            e = group[0]
            ordinary.append(e)
            uf.merge(*g.edges[e])
            continue
        required.extend(group)
        path, chord = [], None
        for e in group:
            u, v = g.edges[e]
            if depth[u] > depth[v]:
                u, v = v, u
            if e in tree:
                path.append((u, v))
            else:
                chord = (u, v)
        path.sort(key=lambda p: depth[p[0]])
        virtual.extend((a[1], b[0]) for a, b in zip(path, path[1:]))
        if chord:
            virtual.extend([(chord[0], path[0][0]), (chord[1], path[-1][1])])
        else:
            virtual.append((path[0][0], path[-1][1]))
    if not required:
        return None
    # Virtual links stand for mandatory excursions through other components.
    # The extra degree-two vertex forces both halves. Neither half is emitted.
    for u, v in virtual:
        uf.merge(u, v)
    groups = defaultdict(list)
    index = [0] * n
    for u in range(n):
        row = groups[uf.find(u)]
        index[u] = len(row)
        row.append(u)
    block = {k: (len(r), [], []) for k, r in groups.items() if len(r) > 1}
    for e in sorted(ordinary):
        u, v = g.edges[e]
        _, edges, ids = block[uf.find(u)]
        edges.append((index[u], index[v]))
        ids.append(e)
    for u, v in virtual:
        if u == v:
            continue
        k = uf.find(u)
        size, edges, ids = block[k]
        edges.extend([(index[u], size), (index[v], size)])
        ids.extend([-1, -1])
        block[k] = size + 1, edges, ids
    return required, [
        (Graph(size, edges), ids)
        for size, edges, ids in sorted(block.values(), key=lambda x: -x[0])
    ]
