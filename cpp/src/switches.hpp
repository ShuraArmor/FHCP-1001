#pragma once
#include "waves.hpp"
// A forced port of a square uses one exterior link. On the other
// three ports exactly one of {B absent, C present, D absent} holds.
struct SwitchNet {
    const Field &f;
    const G &g;
    struct Quad {
        int a, b, c, d, ab, bc, cd, da;
    };
    struct Link {
        int x, y, edge;
    };
    vector<Quad> quads;
    vector<Link> wires;
    V slot, port, region, nodes, locked;
    vector<V> adj;
    bool valid = false;
    SwitchNet(const Field &s)
        : f(s), g(f.g), slot(f.n, -1), port(f.n, -1), region(f.n, -1), adj(f.n) {
        for (int a = 0; a < f.n; a++)
            if (f.used[a] == 1 && region[a] < 0 && f.freec[a] == 2) {
                V q;
                for (int e : g.adj[a])
                    if (!f.val[e])
                        q.push_back(e);
                int b = g.nb(a, q[0]), d = g.nb(a, q[1]);
                if (region[b] >= 0 || region[d] >= 0 || b == d)
                    continue;
                for (int bc : g.adj[b])
                    if (!f.val[bc] && bc != q[0]) {
                        int c = g.nb(b, bc);
                        if (c == d || c == a || region[c] >= 0)
                            continue;
                        for (int cd : g.adj[c])
                            if (!f.val[cd] && g.nb(c, cd) == d && region[a] < 0) {
                                quads.push_back({a, b, c, d, q[0], bc, cd, q[1]});
                                int k = 0;
                                for (int v : {a, b, c, d})
                                    region[v] = a, slot[v] = k++;
                            }
                    }
            }
        if (quads.empty())
            return;
        for (int i = 0; i < f.n; i++)
            if (f.used[i] < 2 && region[i] < 0)
                region[i] = i;
        auto add = [&](int a, int b, int edge) {
            int u = region[a], v = region[b], id = wires.size();
            if (u < 0 || v < 0 || u == v)
                return false;
            wires.push_back({a, b, edge});
            adj[u].push_back(id);
            adj[v].push_back(id);
            if (slot[a] >= 0)
                port[a] = id;
            if (slot[b] >= 0)
                port[b] = id;
            if (edge < 0)
                locked.push_back(id);
            return true;
        };
        for (int i = 0; i < f.n; i++)
            if (f.used[i] == 1 && i < f.peer[i] && !add(i, f.peer[i], -1))
                return;
        for (int e = 0; e < f.m; e++)
            if (!f.val[e]) {
                auto [u, v] = g.E[e];
                if (region[u] != region[v] && !add(u, v, e))
                    return;
            }
        for (int v = 0; v < f.n; v++)
            if (region[v] == v) {
                nodes.push_back(v);
                if (slot[v] < 0) {
                    if (adj[v].size() != 3)
                        return;
                } else if (adj[v].size() != 4)
                    return;
            }
        for (auto &q : quads) {
            for (int u : {q.a, q.b, q.c, q.d})
                if (port[u] < 0)
                    return;
        }
        valid = true;
    }
    V expand(const V &val) {
        V p(f.n), choose(f.m);
        iota(p.begin(), p.end(), 0);
        auto root = [&](int i) {
            while (i != p[i])
                i = p[i] = p[p[i]];
            return i;
        };
        auto take = [&](int e) {
            auto [a, b] = g.E[e];
            p[root(a)] = root(b);
            choose[e] = 1;
        };
        for (int i = 0; i < f.m; i++)
            if (f.val[i] == 1)
                take(i);
        for (int j = 0; j < int(wires.size()); j++)
            if (!val[j] && wires[j].edge >= 0)
                take(wires[j].edge);
        for (auto &q : quads) {
            if (!val[port[q.c]]) {
                take(q.ab);
                take(q.cd);
            } else if (!val[port[q.b]]) {
                take(q.da);
                take(q.cd);
                take(q.bc);
            } else {
                take(q.ab);
                take(q.bc);
                take(q.cd);
            }
        }
        // Each four-port square joining distinct loops merges them by flipping.
        for (auto &q : quads)
            if (!val[port[q.c]] && root(q.a) != root(q.c)) {
                choose[q.ab] = choose[q.cd] = 0;
                take(q.bc);
                take(q.da);
            }
        Field full(g);
        for (int e = 0; e < f.m; e++)
            if (choose[e] && !full.mark(e, 1))
                return {};
        return full.tour();
    }
};
