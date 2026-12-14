#pragma once
#include "chain.hpp"
#include "waves.hpp"
struct Sea {
    int n;
    vector<V> rules;
    Sea(const Routes &r, int mode) : n(r.n) {
        for (int i = 0; i < n; i++) {
            V c;
            for (int x = 6 * i; x < 6 * i + 6; x++) {
                for (int l : c)
                    rules.push_back({l + 1, 2 * x + 1});
                c.push_back(2 * x);
            }
            rules.push_back(c);
        }
        for (int x = 0; x < n * 6; x++)
            for (int d = 0; d < 2; d++) {
                V c = {2 * x + 1};
                for (int v : r.adj[d][x])
                    if (v >= 0)
                        c.push_back(2 * v);
                rules.push_back(c);
            }
        if (!mode)
            return;
        // Balance incoming and outgoing counts in each bipartite component.
        V seen(12 * n);
        for (int x = 0; x < n * 6; x++)
            if (!seen[2 * x]) {
                V q = {2 * x};
                seen[2 * x] = 1;
                int balance = 0;
                for (int j = 0; j < int(q.size()); j++) {
                    int l = q[j], d = l & 1;
                    balance += d;
                    for (int w : r.adj[d][l / 2])
                        if (w >= 0 && !seen[w * 2 + 1 - d])
                            q.push_back(w * 2 + 1 - d), seen[q.back()] = 1;
                }
                if (q.size() > 8)
                    continue;
                for (int z = 1; z < (1 << q.size()); z++) {
                    int k = __builtin_popcount(z);
                    if (k != balance + 1 && k != int(q.size()) - balance + 1)
                        continue;
                    for (int d : {0, 1})
                        if (k == (d ? balance : int(q.size()) - balance) + 1) {
                            V c;
                            for (int j = 0; j < int(q.size()); j++)
                                if (z >> j & 1)
                                    c.push_back(q[j] ^ d);
                            rules.push_back(c);
                        }
                }
            }
    }
    bool init(Waves &s) {
        for (auto &c : rules) {
            if (c.size() > 1)
                s.add(c);
            else if (c.empty() || s.no(c[0]))
                return false;
            else if (!s.yes(c[0]))
                s.setlit(c[0], -1);
        }
        return true;
    }
};
