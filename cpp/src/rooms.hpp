#pragma once
#include "field.hpp"
// Each path endpoint needs one link. Split links into internal (touch a
// low-degree endpoint) and external. For an independent low side and
// |high|-|low|=2 exactly two stubs of the region must be used externally.
struct RoomSet {
    struct Route {
        int a, b;
        V edges;
    };

    V bias;
    int regions = 0, options = 0;

    V mapto, mate, side;
    vector<V> inside;
    const Field &f;
    bool valid = false;
    RoomSet(const Field &root)
        : mapto(root.n, -1), mate(root.n, -1), side(root.n, -1), inside(root.n), f(root) {
        const G &g = f.g;
        V label(f.n, -1), busy(f.n);
        for (int i = 0; i < f.n; i++)
            if (f.used[i] == 1 && label[i] < 0) {
                V q = {i};
                label[i] = i;
                bool ok = true;
                int diff = 0;
                for (int z = 0; z < int(q.size()); z++) {
                    int u = q[z], v = f.peer[u];
                    diff += f.freec[u] > 2 ? 1 : -1;
                    if (label[v] < 0)
                        q.push_back(v), label[v] = i;
                    for (int e : g.adj[u])
                        if (!f.val[e]) {
                            int w = g.nb(u, e);
                            if (f.freec[u] > 2 && f.freec[w] > 2)
                                continue;
                            if (f.freec[u] == 2 && f.freec[w] == 2)
                                ok = false;
                            if (label[w] < 0)
                                q.push_back(w), label[w] = i;
                        }
                }
                if (!ok || diff != 2 || q.size() > 36 || q.size() < 4)
                    continue;
                V outside;
                for (int u : q)
                    if (f.freec[u] > 2)
                        for (int e : g.adj[u])
                            if (!f.val[e] && f.freec[g.nb(u, e)] > 2) {
                                if (label[g.nb(u, e)] == i)
                                    continue;
                                outside.push_back(e);
                            }
                if (!ok || outside.empty() || outside.size() > 50)
                    continue;
                vector<Route> routes;
                V path;
                int cost = 0;
                auto walk = [&](auto &&self, int begin, int u) -> void {
                    if (++cost > 6000)
                        return;
                    if ((path.size() + 1) * 2 == q.size()) {
                        if (f.freec[u] > 2 && begin < u)
                            routes.push_back({begin, u, path});
                        return;
                    }
                    for (int e : g.adj[u])
                        if (!f.val[e]) {
                            int v = g.nb(u, e);
                            if (label[v] != i || busy[v] || (f.freec[u] > 2 && f.freec[v] > 2))
                                continue;
                            busy[v] = busy[f.peer[v]] = 1;
                            path.push_back(2 * e);
                            self(self, begin, f.peer[v]);
                            path.pop_back();
                            busy[v] = busy[f.peer[v]] = 0;
                        }
                };
                for (int u : q)
                    if (f.freec[u] > 2) {
                        busy[u] = busy[f.peer[u]] = 1;
                        walk(walk, u, f.peer[u]);
                        busy[u] = busy[f.peer[u]] = 0;
                    }
                if (cost > 6000 || routes.empty())
                    continue;
                for (int u : q)
                    if (f.freec[u] > 2) {
                        int k = 0;
                        for (auto &r : routes)
                            k += r.a == u || r.b == u;
                        if (k != 1)
                            ok = false;
                    }
                if (!ok)
                    continue;
                regions++;
                options += routes.size();
                for (auto &r : routes) {
                    mate[r.a] = r.b;
                    mate[r.b] = r.a;
                    inside[r.a] = inside[r.b] = r.edges;
                }
                for (int v : q)
                    mapto[v] = regions - 1;
            }
        if (!regions)
            return;
        int groups = regions;
        for (int u = 0; u < f.n; u++)
            if (f.used[u] == 1 && mapto[u] < 0) {
                int v = f.peer[u];
                mapto[u] = mapto[v] = groups++;
                mate[u] = v;
                mate[v] = u;
            }
        for (int i = 0; i < f.n; i++)
            if (f.used[i] == 1 && side[i] < 0) {
                V q = {i};
                side[i] = 0;
                for (int j = 0; j < int(q.size()); j++) {
                    int v = q[j];
                    auto other = [&](int w) {
                        if (side[w] < 0)
                            side[w] = side[v] ^ 1, q.push_back(w);
                        return side[v] != side[w];
                    };
                    if (!other(f.peer[v]))
                        return;
                    for (int e : g.adj[v])
                        if (!f.val[e] && !other(g.nb(v, e)))
                            return;
                }
            }
        valid = groups >= 3 && groups == regions && options == groups * 6;
    }
};
