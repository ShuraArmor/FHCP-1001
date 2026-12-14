#pragma once
#include "sea.hpp"
struct Vessel {
    const Routes &r;
    int models = 0, splits = 0;
    V path;
    Vessel(const Routes &r) : r(r) {}
    bool follow(int x, int k, const V &val, V &used) {
        path[k] = x;
        if (k + 1 == r.n)
            return r.adj[0][x][0] == path[0] || r.adj[0][x][1] == path[0];
        used[x] = 1;
        for (int w : r.adj[0][x])
            if (w >= 0 && !val[w] && !used[w] && follow(w, k + 1, val, used))
                return true;
        used[x] = 0;
        return false;
    }
    bool ban(Waves &y, V c) {
        V l;
        for (int i : c)
            if (y.level[i / 2])
                l.push_back(i);
        if (l.empty())
            return false;
        sort(l.begin(), l.end(), [&](int a, int b) { return y.level[a / 2] > y.level[b / 2]; });
        l.erase(unique(l.begin(), l.end()), l.end());
        return y.learn(y.add(l));
    }
    bool solve(Waves &y, Tm::time_point stop, const atomic<bool> *done = nullptr) {
        path.resize(r.n);
        while (Tm::now() < stop) {
            V val = y.run(stop, done, 1000000);
            if (val.empty())
                return false;
            models++;
            int m = val.size();
            V all, seen(m), q;
            for (int i = 0; i < m; i++)
                if (!val[i])
                    all.push_back(i);
            assert(int(all.size()) == r.n);
            if (follow(all.front(), 0, val, seen))
                return true;
            V best;
            for (int u : all)
                if (!seen[u]) {
                    seen[u] = 1;
                    q = {u};
                    for (int j = 0; j < int(q.size()); j++)
                        for (int d = 0; d < 2; d++)
                            for (int w : r.adj[d][q[j]])
                                if (w >= 0 && !val[w] && !seen[w])
                                    seen[w] = 1, q.push_back(w);
                    if (q.size() < all.size()) {
                        splits++;
                        for (int d = 0; d < 2; d++) {
                            V c = {2 * u + 1};
                            for (int a : q)
                                for (int w : r.adj[d][a])
                                    if (w >= 0 && val[w])
                                        c.push_back(2 * w);
                            if (best.empty() || c.size() < best.size())
                                best = c;
                        }
                    }
                }
            if (best.empty())
                for (int u : all)
                    best.push_back(2 * u + 1);
            if (!ban(y, best))
                return false;
        }
        return false;
    }
};
