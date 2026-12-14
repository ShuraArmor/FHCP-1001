"""Recover a connected tour using the periods discovered on this network."""

from time import perf_counter


def join(net, p, b, triples, periods, until):
    # A switch replaces three outgoing links, joining three periods.
    length = len(periods[0])
    ix = {x: i for i, row in enumerate(periods) for x in row}
    bits = [sum(1 << g for g in {x // 6 for x in row}) for row in periods]
    links = [[] for _ in periods]
    for tri in triples:
        a, c, d = [ix[x] for x in tri]
        mask = bits[a] | bits[c] | bits[d]
        if mask.bit_count() == 3 * length:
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
        if bits[i].bit_count() == length:
            if path := visit(1 << i, bits[i]):
                return path


def flexible(net, p, triples, periods, until):
    """Rank subsets of regions that may break away from a full period cover."""
    part = [-1] * net.m
    components = []
    options = [[] for _ in range(net.n)]
    for row in periods:
        groups = {v // 6 for v in row}
        if len(groups) == len(row):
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
        if perf_counter() >= until:
            return
        if not groups:
            yield []
            return
        for take, row in options[min(groups)]:
            if take <= groups:
                for tail in covers(groups - take):
                    yield row + tail

    # Small discovered periods can create many more covers than the original
    # benchmark. Abandon this heuristic before materializing unbounded lists.
    modes = []
    for groups in components:
        rows = []
        for row in covers(groups):
            if len(rows) >= 4096 or perf_counter() >= until:
                return
            rows.append(row)
        modes.append(rows)
    ranks = []
    borders = [sum(1 << i for i in {part[x] for x in tri}) for tri in triples]
    for mask in range(1, 1 << h):
        if perf_counter() >= until:
            return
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


def courses(net, plan, until):
    # Each switch merges three orbits, reducing the number of loops by two.
    # An odd full cover can reach one loop. Other covers need broken orbits.
    count, remainder = divmod(net.n, plan.p_length)
    if not remainder and count % 2:
        if path := join(net, plan.p, plan.b, plan.triples, plan.orbits, until):
            return path
    return flexible(net, plan.p, plan.triples, plan.orbits, until)
