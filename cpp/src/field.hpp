#pragma once
#include <bits/stdc++.h>
using namespace std;
using V = vector<int>;
struct G {
    int n, m, id;
    vector<pair<int, int>> E;
    vector<V> adj;
    bool read(ifstream &f, int k) {
        id = k;
        if (!f.read((char *)&n, 4))
            return false;
        f.read((char *)&m, 4);
        adj.assign(n, {});
        E.resize(m);
        for (int i = 0; i < m; i++) {
            int a, b;
            f.read((char *)&a, 4);
            f.read((char *)&b, 4);
            E[i] = {a, b};
            adj[a].push_back(i);
            adj[b].push_back(i);
        }
        return true;
    }
    int nb(int v, int e) const {
        return E[e].first ^ E[e].second ^ v;
    }
};
struct Field {
    const G &g;
    int n, m;
    V val, used, freec, peer, ds, sz, q, log;
    struct Undo {
        int e, x, y, u, v;
    };
    vector<Undo> undo;
    bool watch = false;
    int work = 0;
    void restore(int to) {
        q.clear();
        while (int(undo.size()) > to) {
            auto [e, x, y, u, v] = undo.back();
            undo.pop_back();
            auto [a, b] = g.E[e];
            freec[a]++;
            freec[b]++;
            if (val[e] > 0) {
                used[a]--;
                used[b]--;
                peer[u] = a;
                peer[v] = b;
                if (x != y) {
                    ds[y] = y;
                    sz[x] -= sz[y];
                }
            }
            val[e] = 0;
        }
    }
    bool probe(int e, int s) {
        int to = undo.size();
        bool ok = mark(e, s) && propagate();
        work += int(undo.size()) - to;
        restore(to);
        return ok;
    }
    int sieve(int rounds, int cap) {
        int count = 0;
        watch = true;
        for (int r = 0; r < rounds; r++) {
            int prev = count;
            for (int j = 0; j < m; j++) {
                int e = r % 2 ? m - 1 - j : j;
                if (val[e])
                    continue;
                if (work > cap)
                    break;
                int s = !probe(e, 1) ? -1 : !probe(e, -1) ? 1 : 0;
                if (s) {
                    count++;
                    if (!mark(e, s) || !propagate())
                        throw runtime_error("empty");
                }
            }
            if (count == prev)
                break;
        }
        watch = false;
        undo.clear();
        return count;
    }
    Field(const G &g) : g(g), n(g.n), m(g.m), val(m), used(n), freec(n), peer(n), ds(n), sz(n, 1) {
        for (int i = 0; i < n; i++) {
            ds[i] = peer[i] = i;
            freec[i] = g.adj[i].size();
            if (freec[i] <= 2)
                q.push_back(i);
        }
    }
    int root(int u) const {
        while (ds[u] != u)
            u = ds[u];
        return u;
    }
    bool mark(int e, int s) {
        if (val[e])
            return val[e] == s;
        auto [a, b] = g.E[e];
        int x = root(a), y = root(b);
        if (s > 0 && (used[a] == 2 || used[b] == 2 || (x == y && sz[x] < n)))
            return false;
        if (sz[x] < sz[y])
            swap(x, y);
        if (watch)
            undo.push_back({e, x, y, peer[a], peer[b]});
        val[e] = s;
        freec[a]--;
        freec[b]--;
        q.push_back(a);
        q.push_back(b);
        if (s > 0) {
            if (sz[x] < sz[y])
                swap(x, y);
            int u = peer[a], v = peer[b];
            peer[u] = v;
            peer[v] = u;
            used[a]++;
            used[b]++;
            if (x != y) {
                ds[y] = x;
                sz[x] += sz[y];
            }
            if (sz[x] < n && u != v) {
                if (g.adj[u].size() > g.adj[v].size())
                    swap(u, v);
                for (int j : g.adj[u])
                    if (!val[j] && g.nb(u, j) == v && !mark(j, -1))
                        return false;
            }
        }
        return true;
    }
    bool propagate() {
        while (!q.empty()) {
            int u = q.back();
            q.pop_back();
            if (used[u] > 2 || freec[u] + used[u] < 2)
                return false;
            if (!freec[u] || (used[u] < 2 && freec[u] + used[u] > 2))
                continue;
            int s = used[u] == 2 ? -1 : 1;
            for (int e : g.adj[u])
                if (!val[e] && !mark(e, s))
                    return false;
        }
        return true;
    }
    V tour() const {
        if (count(val.begin(), val.end(), 1) != n)
            return {};
        V path = {0};
        int last = -1;
        for (int j = 0; j < n; j++) {
            int u = path.back(), v = -1;
            for (int e : g.adj[u])
                if (val[e] == 1 && g.nb(u, e) != last) {
                    v = g.nb(u, e);
                    break;
                }
            if (v < 0)
                return {};
            if (!v)
                return j + 1 == n ? path : V{};
            last = u;
            path.push_back(v);
        }
        return {};
    }
};
