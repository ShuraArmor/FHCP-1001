#pragma once
#include "device.hpp"
struct Sequence {
    V events, edges;
    int width = 0;
    Sequence(const G &g) {
        int n = g.n;
        vector<V> nb(n);
        int start = 0;
        for (int u = 0; u < n; u++) {
            if (g.adj[u].size() < g.adj[start].size())
                start = u;
            for (int e : g.adj[u])
                nb[u].push_back(g.nb(u, e));
            sort(nb[u].begin(), nb[u].end(), [&](int a, int b) {
                return make_pair(g.adj[a].size(), a) < make_pair(g.adj[b].size(), b);
            });
        }
        V bfs = {start}, seen(n);
        seen[start] = 1;
        for (int i = 0; i < (int)bfs.size(); i++)
            for (int v : nb[bfs[i]])
                if (!seen[v])
                    seen[v] = 1, bfs.push_back(v);
        if ((int)bfs.size() != n)
            return;
        auto cost = [&](const V &order) {
            int w = 0, area = 0, active = 0;
            V s(n);
            for (int u : order) {
                if (s[u] == 1)
                    active--;
                s[u] = 2;
                for (int v : nb[u])
                    if (!s[v])
                        s[v] = 1, active++;
                if (active > 14)
                    return make_pair(15, 0);
                w = max(w, active);
                area += active;
            }
            return make_pair(w, area);
        };
        V order(n);
        iota(order.begin(), order.end(), 0);
        auto best = cost(order);
        for (int r = 0; r < 2; r++) {
            auto c = cost(bfs);
            if (c < best)
                best = c, order = bfs;
            reverse(bfs.begin(), bfs.end());
        }
        if (best.first > 14)
            return;
        V slot(n, -1), pos(n), left(n), avail;
        for (int i = 0; i < n; i++)
            pos[order[i]] = i, left[i] = g.adj[i].size();
        for (int j = 0; j < 14; j++)
            avail.push_back(j);
        int mask = 0, visited = 0;
        for (int u : order) {
            V row;
            for (int e : g.adj[u])
                if (pos[g.nb(u, e)] > pos[u])
                    row.push_back(e);
            sort(row.begin(), row.end(),
                 [&](int a, int b) { return pos[g.nb(u, a)] < pos[g.nb(u, b)]; });
            for (int e : row) {
                int v = g.nb(u, e);
                for (int a : {u, v})
                    if (slot[a] < 0) {
                        if (avail.empty()) {
                            edges.clear();
                            return;
                        }
                        slot[a] = avail.back();
                        avail.pop_back();
                        mask |= 1 << slot[a];
                        visited++;
                    }
                width = max(width, 14 - (int)avail.size());
                events.insert(events.end(),
                              {slot[u], slot[v], --left[u], --left[v], visited == n ? mask : -1});
                edges.push_back(e);
                for (int a : {u, v})
                    if (!left[a]) {
                        avail.push_back(slot[a]);
                        mask ^= 1 << slot[a];
                    }
            }
        }
    }
};
