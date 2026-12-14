#pragma once
#include "field.hpp"
using U64 = unsigned long long;
struct Cuts {
    V comp, order, group;
    vector<V> parts, classes;
    vector<pair<int, int>> forced;
    Cuts(const G &g, int seed = 1958) : comp(g.n, -1), group(g.m, -1) {
        mt19937_64 rng(seed);
        V par(g.n, -1);
        V tree(g.m);
        order.push_back(0);
        par[0] = -2;
        V depth(g.n), iter(g.n), st = {0};
        while (!st.empty()) {
            int v = st.back();
            if (iter[v] == int(g.adj[v].size())) {
                st.pop_back();
                continue;
            }
            int e = g.adj[v][iter[v]++], w = g.nb(v, e);
            if (par[w] == -1) {
                par[w] = e;
                depth[w] = depth[v] + 1;
                order.push_back(w);
                tree[e] = 1;
                st.push_back(w);
            }
        }
        if (int(order.size()) != g.n)
            return;
        vector<U64> code(g.m), x(g.n);
        for (int i = 0; i < g.m; i++)
            if (!tree[i]) {
                auto [a, b] = g.E[i];
                code[i] = rng();
                x[a] ^= code[i];
                x[b] ^= code[i];
            }
        for (int j = int(order.size()) - 1; j > 0; j--) {
            int v = order[j], e = par[v];
            code[e] = x[v];
            x[g.nb(v, e)] ^= x[v];
        }
        unordered_map<U64, int> first;
        first.reserve(g.m);
        for (int i = 0; i < g.m; i++) {
            auto [it, ok] = first.emplace(code[i], i);
            if (ok)
                continue;
            int e = it->second;
            if (group[e] < 0) {
                group[e] = classes.size();
                classes.push_back({e});
            }
            int t = group[e];
            group[i] = t;
            classes[t].push_back(i);
        }
        V parent(g.n);
        iota(parent.begin(), parent.end(), 0);
        auto root = [&](int a) {
            while (a != parent[a])
                a = parent[a] = parent[parent[a]];
            return a;
        };
        auto link = [&](int a, int b) { parent[root(a)] = root(b); };
        for (int i = 0; i < g.m; i++)
            if (group[i] < 0)
                link(g.E[i].first, g.E[i].second);
        // In an undirected DFS every non-tree edge spans a path of ancestors.
        // In each series class, tree edges lie on one such path. Reconnect the
        // intervening segments by virtual mandatory links, leaving separate torsos.
        for (auto &c : classes) {
            vector<pair<int, int>> path;
            int top = -1, bot = -1;
            for (int i : c) {
                auto [a, b] = g.E[i];
                if (depth[a] > depth[b])
                    swap(a, b);
                if (tree[i])
                    path.emplace_back(a, b);
                else {
                    top = a;
                    bot = b;
                }
            }
            if (path.empty())
                return;
            sort(path.begin(), path.end(),
                 [&](auto x, auto y) { return depth[x.first] < depth[y.first]; });
            for (int j = 1; j < int(path.size()); j++)
                forced.emplace_back(path[j - 1].second, path[j].first);
            if (top < 0)
                forced.emplace_back(path.front().first, path.back().second);
            else {
                forced.emplace_back(top, path.front().first);
                forced.emplace_back(bot, path.back().second);
            }
        }
        for (auto [a, b] : forced)
            link(a, b);
        V idx(g.n, -1);
        for (int v = 0; v < g.n; v++) {
            int r = root(v);
            if (idx[r] < 0) {
                idx[r] = parts.size();
                parts.push_back({});
            }
            comp[v] = idx[r];
            parts[comp[v]].push_back(v);
        }
    }
};
struct Piece {
    G g;
    V origin;
    int real = 0;
    void edge(int a, int b, int source) {
        int j = g.m++;
        g.E.emplace_back(a, b);
        g.adj[a].push_back(j);
        g.adj[b].push_back(j);
        origin.push_back(source);
    }
};
vector<Piece> split(const G &g, const Cuts &c) {
    vector<Piece> parts(c.parts.size());
    V label(g.n);
    for (int i = 0; i < int(parts.size()); i++) {
        auto &t = parts[i];
        t.g.n = t.real = c.parts[i].size();
        t.g.m = 0;
        t.g.id = g.id;
        t.g.adj.resize(t.real);
        for (int j = 0; j < t.real; j++)
            label[c.parts[i][j]] = j;
    }
    for (int i = 0; i < g.m; i++)
        if (c.group[i] < 0) {
            auto [a, b] = g.E[i];
            parts[c.comp[a]].edge(label[a], label[b], i);
        }
    for (auto [a, b] : c.forced)
        if (a != b) {
            auto &t = parts[c.comp[a]];
            int z = t.g.n++;
            t.g.adj.emplace_back();
            t.edge(label[a], z, -1);
            t.edge(label[b], z, -1);
        }
    return parts;
}
