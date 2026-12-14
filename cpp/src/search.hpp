#pragma once
#include "cuts.hpp"
#include "pulse.hpp"
// Reversible trial states: select a high-impact edge using local propagation
// of two hypotheses. Keep only the changes on the active chain of hypotheses.
struct Explore {
    Field &f;
    mt19937 rng;
    int budget, depth = 0, probes = 0, visits = 0;
    V list, score;
    int width, mode;
    Explore(Field &f, int seed, int limit, int w, int mode)
        : f(f), rng(seed), budget(limit), score(f.m), width(w), mode(mode) {
        f.watch = true;
        for (int e = 0; e < f.m; e++)
            if (!f.val[e])
                list.push_back(e);
        shuffle(list.begin(), list.end(), rng);
        for (int e : list) {
            auto [a, b] = f.g.E[e];
            score[e] = max(f.freec[a], f.freec[b]) * 5 - min(f.freec[a], f.freec[b]);
        }
        if (mode == 1 || mode == 2)
            stable_sort(list.begin(), list.end(), [&](int a, int b) {
                return mode == 1 ? score[a] > score[b] : score[a] < score[b];
            });
    }
    bool run() {
        struct Decision {
            int level, e, sign, first;
        };
        vector<Decision> stack;
        int i = 0;
        bool valid = true;
        while (f.work < budget) {
            if (!valid) {
                if (stack.empty())
                    return false;
                auto d = stack.back();
                stack.pop_back();
                f.restore(d.level);
                i = d.first;
                valid = f.mark(d.e, d.sign) && f.propagate();
                f.work++;
                continue;
            }
            while (i < int(list.size()) && f.val[list[i]])
                i++;
            if (i == int(list.size()))
                return !f.tour().empty();
            int best = -1, dir = 0;
            long long top = -1;
            bool force = false;
            visits++;
            int len = width + (stack.empty() ? min(36, width * 3) : 0);
            for (int j = i; j < int(list.size()) && len && f.work < budget; j++) {
                int e = list[j];
                if (f.val[e])
                    continue;
                len--;
                probes++;
                int t = f.work;
                bool pos = f.probe(e, 1);
                int a = f.work - t;
                t = f.work;
                bool neg = f.probe(e, -1);
                int b = f.work - t;
                if (!pos || !neg) {
                    force = true;
                    int s = pos ? 1 : neg ? -1 : 0;
                    valid = s && f.mark(e, s) && f.propagate();
                    break;
                }
                long long strength = 1LL * (a + 2) * (b + 2);
                if (strength > top) {
                    top = strength;
                    best = e;
                    dir = a > b ? 1 : -1;
                }
            }
            if (force || best < 0)
                continue;
            if (mode == 3)
                dir = -dir;
            stack.push_back({int(f.undo.size()), best, -dir, i});
            depth = max(depth, int(stack.size()));
            valid = f.mark(best, dir) && f.propagate();
        }
        return false;
    }
};
