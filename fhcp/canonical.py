"""Symmetry reduction of six-route networks. No graph identifiers are used."""

from .routes import Network


def colors(net, root=-1, d=0):
    m = net.m
    c = [1] * m
    if root >= 0:
        c[root] = 2
    count = max(c)
    for _ in range(48):
        group = [tuple(sorted(c[i : i + 6])) for i in range(0, m, 6)]
        keys = [
            (
                c[i],
                group[i // 6],
                tuple(sorted(c[j] for j in net.adj[d][i])),
                tuple(sorted(c[j] for j in net.adj[1 - d][i])),
            )
            for i in range(m)
        ]
        ranks = {x: i + 1 for i, x in enumerate(sorted(set(keys)))}
        c = [ranks[x] for x in keys]
        if len(ranks) in (count, m):
            break
        count = len(ranks)
    return c


def anchors(net, d=0):
    return [i for i, x in enumerate(colors(net, -1, d)) if x == 1]


def network(links, m):
    return Network([range(i, i + 6) for i in range(0, m, 6)], dict.fromkeys(links))


def fold(net):
    """Only fold after checking the candidate involution on every arc."""
    roots = anchors(net)
    if len(roots) != 4:
        return
    m = net.m
    c = colors(net, roots[0])
    if max(c) != m:
        return
    for root in roots[1:]:
        other = colors(net, root)
        if max(other) != m:
            continue
        ix = {x: i for i, x in enumerate(other)}
        flip = [ix[x] for x in c]
        if any(
            flip[v] != i or v // 6 == i // 6 or flip[i // 6 * 6] // 6 != v // 6
            for i, v in enumerate(flip)
        ):
            continue
        if any((flip[i], flip[j]) not in net.links for i, j in net.links):
            continue
        reps = [i for i, v in enumerate(flip) if i < v]
        label = {u: k for k, v in enumerate(reps) for u in (v, flip[v])}
        links = [
            (label[i], label[j])
            for i in reps
            for j in net.adj[0][i]
            if label[i] // 6 != label[j] // 6
        ]
        return network(links, len(reps)), label, reps


def canonical(net):
    best = None
    m = net.m
    for d in (0, 1):
        roots = anchors(net, d)
        if len(roots) > 12:
            return
        for root in roots:
            c = colors(net, root, d)
            if max(c) != m:
                continue
            lo = [min(c[i : i + 6]) for i in range(0, m, 6)]
            order = sorted(range(m), key=lambda i: (lo[i // 6], c[i]))
            ix = {v: i for i, v in enumerate(order)}
            data = tuple(tuple(sorted(ix[w] for w in net.adj[d][v])) for v in order)
            if best is None or data < best[0]:
                best = (data, order, d)
    if best:
        data, order, d = best
        return network(((i, j) for i, row in enumerate(data) for j in row), m), order, d


def transit(net, until):
    folded = fold(net)
    reduced = folded[0] if folded else net
    view = canonical(reduced)
    if not view:
        return
    target, order, d = view
    path = target.solve(until, name="m22")
    if not path:
        return
    path = [order[i] for i in path]
    if d:
        path.reverse()
    if not folded:
        return path
    _, label, reps = folded
    full = [reps[path[0]]]
    for i in range(1, net.n):
        v = next((v for v in net.adj[0][full[-1]] if label[v] == path[i % len(path)]), None)
        if v is None:
            return
        full.append(v)
    if len({x // 6 for x in full}) == net.n:
        return full
