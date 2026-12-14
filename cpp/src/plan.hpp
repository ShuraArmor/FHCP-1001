#pragma once
#include "order.hpp"
using Key = unsigned long long;
struct Op {
    int a, b, forget, left, level, size;
};
struct Plan {
    vector<Op> ops;
    V slot;
    int depth = 0;
    Plan(const Reduced &g, const Order &o) {
        int n = g.n;
        slot.assign(n, -1);
        for (int i = n - 1; i >= 0; i--) {
            int v = o.order[i], mask = 0;
            for (int u : o.scope[v])
                mask |= 1 << slot[u];
            slot[v] = __builtin_ctz(~mask);
        }
        vector<V> pool(n);
        for (auto [x, y, e] : g.links) {
            if (o.pos[x] > o.pos[y])
                swap(x, y);
            pool[x].push_back(ops.size());
            ops.push_back({slot[x], slot[y], -1, e < 0, 0, 0});
        }
        for (int v : o.order) {
            auto &ps = pool[v];
            sort(ps.begin(), ps.end(), [&](int i, int j) {
                return make_pair(ops[i].level, i) < make_pair(ops[j].level, j);
            });
            if (ps.size() == 1)
                ps.push_back(-1);
            int cur = ps[0];
            for (int j = 1; j < (int)ps.size(); j++) {
                int z = ps[j], lost = ops[cur].size + (z < 0 ? 0 : ops[z].size),
                    h = 1 + max(ops[cur].level, z < 0 ? 0 : ops[z].level);
                bool final = j + 1 == (int)ps.size();
                ops.push_back({cur, z, final ? slot[v] : -1, n - lost, h, lost + int(final)});
                cur = ops.size() - 1;
                depth = max(h, depth);
            }
            int near = -1;
            for (int u : o.scope[v])
                if (near < 0 || o.pos[u] < o.pos[near])
                    near = u;
            if (near >= 0)
                pool[near].push_back(cur);
        }
    }
};
