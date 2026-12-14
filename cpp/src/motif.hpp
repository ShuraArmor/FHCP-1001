#pragma once
#include "cuts.hpp"
using Mask = unsigned __int128;
int bits(Mask a) {
    return __builtin_popcountll(a) + __builtin_popcountll(a >> 64);
}
struct Motif {
    Field &f;
    const G &g;
    struct Tile {
        V verts;
        vector<pair<int, Mask>> incidence;
        Mask live = 0;
        int options = 0;
    };
    vector<Tile> tiles;
    vector<vector<pair<int, Mask>>> uses;
    vector<pair<int, Mask>> restore;
    V home, weight;
    mt19937 rng;
    int attempts = 0, peak = 0;
    Motif(Field &f, int seed) : f(f), g(f.g), uses(g.m), home(g.n, -1), rng(seed) {}
    bool build(int limit) {
        f.watch = true;
        for (int u = 0; u < g.n; u++)
            if (f.used[u] == 1 && home[u] < 0) {
                int v = f.peer[u];
                home[u] = home[v] = tiles.size();
                tiles.push_back({{u, v}, {}});
            }
        for (int i = 0; i < g.m; i++)
            if (!f.val[i]) {
                auto [u, v] = g.E[i];
                int a = home[u], b = home[v];
                if (a == b || a < 0 || b < 0 ||
                    int(tiles[a].verts.size() + tiles[b].verts.size()) > limit)
                    continue;
                auto &adj = g.adj[f.peer[u]];
                bool match = false;
                for (int j : adj)
                    if (!f.val[j] && g.nb(f.peer[u], j) == f.peer[v]) {
                        match = true;
                        break;
                    }
                if (!match)
                    continue;
                int outer = 0;
                for (int h : {a, b})
                    for (int w : tiles[h].verts)
                        for (int j : g.adj[w])
                            if (!f.val[j]) {
                                int c = home[g.nb(w, j)];
                                outer += c != a && c != b;
                            }
                if (outer > 15)
                    continue;
                for (int w : tiles[b].verts) {
                    home[w] = a;
                    tiles[a].verts.push_back(w);
                }
                tiles[b].verts.clear();
            }
        tiles.erase(
            remove_if(tiles.begin(), tiles.end(), [](const Tile &t) { return t.verts.empty(); }),
            tiles.end());
        V take;
        vector<Mask> masks(g.m);
        for (int id = 0; id < int(tiles.size()); id++) {
            Tile &t = tiles[id];
            V es;
            for (int v : t.verts) {
                home[v] = id;
                for (int j : g.adj[v])
                    if (!f.val[j])
                        es.push_back(j);
            }
            sort(es.begin(), es.end());
            es.erase(unique(es.begin(), es.end()), es.end());
            for (int e : es)
                masks[e] = 0;
            auto scan = [&](auto &&rec, int k) -> bool {
                while (k < int(t.verts.size()) && f.used[t.verts[k]] == 2)
                    k++;
                if (k == int(t.verts.size())) {
                    if (t.options == 128)
                        return false;
                    Mask bit = Mask(1) << t.options++;
                    t.live |= bit;
                    for (int e : take)
                        masks[e] |= bit;
                    return true;
                }
                int v = t.verts[k];
                for (int e : g.adj[v])
                    if (!f.val[e]) {
                        int to = f.undo.size();
                        if (f.mark(e, 1)) {
                            take.push_back(e);
                            bool ok = rec(rec, k + 1);
                            take.pop_back();
                            if (!ok) {
                                f.restore(to);
                                return false;
                            }
                        }
                        f.restore(to);
                    }
                return true;
            };
            if (!scan(scan, 0) || !t.live)
                return false;
            peak = max(peak, t.options);
            for (int e : es) {
                t.incidence.emplace_back(e, masks[e]);
                uses[e].emplace_back(id, masks[e]);
            }
        }
        weight.resize(tiles.size());
        for (int i = 0; i < int(tiles.size()); i++)
            if (!emit(i))
                return false;
        return flood(0);
    }
    bool emit(int i) {
        auto &t = tiles[i];
        for (auto [e, m] : t.incidence)
            if (!(m & t.live) || !(t.live & ~m)) {
                if (!f.mark(e, (m & t.live) ? 1 : -1))
                    return false;
            }
        return true;
    }
    bool flood(int from) {
        while (from < int(f.undo.size())) {
            if (!f.propagate())
                return false;
            int e = f.undo[from++].e;
            for (auto [i, m] : uses[e]) {
                if (f.val[e] < 0)
                    m = ~m;
                auto &t = tiles[i];
                Mask now = t.live & m;
                if (now == t.live)
                    continue;
                if (!now) {
                    weight[i]++;
                    return false;
                }
                restore.emplace_back(i, t.live);
                t.live = now;
                if (!emit(i)) {
                    weight[i]++;
                    return false;
                }
            }
        }
        return true;
    }
    bool choose(int i, Mask w) {
        int from = f.undo.size();
        restore.emplace_back(i, tiles[i].live);
        tiles[i].live = w;
        return emit(i) && flood(from);
    }
    void reset(int a, int b) {
        f.restore(a);
        while (int(restore.size()) > b) {
            auto [i, mask] = restore.back();
            restore.pop_back();
            tiles[i].live = mask;
        }
    }
    bool solve(int cap, int mode, int d = 0) {
        int i = -1, top = INT_MIN;
        if (attempts > cap || d >= 512)
            return false;
        for (int j = 0; j < (int)tiles.size(); j++) {
            int count = bits(tiles[j].live);
            if (count < 2)
                continue;
            int k = weight[j] * 4000 + int(rng() % 50);
            if (mode == 0)
                k += int(tiles[j].verts.size()) * 35 - count * 50;
            if (mode == 1)
                k -= count * 60;
            if (mode == 2)
                k += int(tiles[j].verts.size()) * 40 + count * 30;
            if (mode == 3)
                k += int(tiles[j].verts.size()) * 1000 - count * 60;
            if (k > top)
                i = j, top = k;
        }
        if (i < 0)
            return !f.tour().empty();
        int a = f.undo.size(), b = restore.size();
        for (Mask left = tiles[i].live; left; left &= left - 1) {
            if (++attempts > cap)
                return false;
            if (choose(i, left & -left) && solve(cap, mode, d + 1))
                return true;
            reset(a, b);
        }
        weight[i]++;
        return false;
    }
};
