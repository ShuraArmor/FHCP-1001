#pragma once
#include "plan.hpp"
#include "link.cuh"
struct Eval {
    int peak = 0;
    long long work = 0, memory = 0;
    V solve(const Field &f, const Reduced &g, const Plan &p, int cap) {
        struct Row {
            Key k;
            int a, b;
        };
        vector<vector<Row>> tables(p.ops.size());
        int idx = 0;
        for (Op op : p.ops) {
            auto &out = tables[idx++];
            if (!op.level) {
                if (!op.left)
                    out.push_back({0, -1, -1});
                out.push_back({edge(op.a, op.b), -1, -1});
                continue;
            }
            auto &x = tables[op.a];
            auto &y = tables[op.b < 0 ? op.a : op.b];
            unordered_set<Key> seen;
            int z = op.b < 0 ? 1 : y.size();
            if ((work += (long long)x.size() * z) > 10000000)
                return {};
            for (int i = 0; i < (int)x.size(); i++)
                for (int j = 0; j < z; j++) {
                    Key k = combine(x[i].k, op.b < 0 ? 0 : y[j].k, op.forget, op.left);
                    if (k != ~0ull && seen.insert(k).second) {
                        out.push_back({k, i, j});
                        if (int(out.size()) > cap)
                            return {};
                    }
                }
            if (out.empty())
                return {};
            peak = max(peak, int(out.size()));
            memory += out.size();
        }
        V use(p.ops.size(), -1);
        use.back() = 0;
        Field ans(f);
        for (int i = int(use.size()) - 1; i >= 0; i--)
            if (use[i] >= 0) {
                auto &r = tables[i][use[i]];
                auto op = p.ops[i];
                if (op.level) {
                    use[op.a] = r.a;
                    if (op.b >= 0)
                        use[op.b] = r.b;
                } else if (r.k && g.links[i].edge >= 0)
                    ans.val[g.links[i].edge] = 1;
            }
        return ans.tour();
    }
};
