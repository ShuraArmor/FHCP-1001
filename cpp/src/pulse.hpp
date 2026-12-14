#pragma once
#include "order.hpp"
using Clock = chrono::steady_clock;
struct Pulse {
    Field &f;
    mt19937 rng;
    int waves = 0, failed = 0, conflicts = 0;
    V list, stamp;
    Pulse(Field &f, int seed) : f(f), rng(seed), stamp(f.m) {
        for (int i = 0; i < f.m; i++)
            if (!f.val[i])
                list.push_back(i);
    }
    // Probe both polarities, compare the number of other edges each can influence.
    bool run(int tries, int width, int budget, int steps) {
        f.watch = true;
        int level = f.undo.size();
        for (int r = 0; r < tries && f.work < budget; r++) {
            f.restore(level);
            shuffle(list.begin(), list.end(), rng);
            int begin = 0;
            for (int i = 0; i < steps && f.work < budget; i++) {
                waves++;
                int tested = 0, best = -1, dir = 1, score = -1;
                while (begin < (int)list.size() && f.val[list[begin]])
                    begin++;
                if (begin == (int)list.size())
                    return !f.tour().empty();
                for (int j = begin; j < (int)list.size() && tested < width; j++) {
                    int e = list[j];
                    if (f.val[e])
                        continue;
                    tested++;
                    int old = f.work;
                    bool pos = f.probe(e, 1);
                    int x = f.work - old;
                    old = f.work;
                    bool neg = f.probe(e, -1);
                    int y = f.work - old;
                    if (!pos || !neg) {
                        best = e;
                        dir = pos ? 1 : neg ? -1 : 0;
                        if (!dir)
                            break;
                        if (!i && level == 0)
                            conflicts++;
                        break;
                    }
                    int rank = 1 + min(x, y) + max(x, y) / 4;
                    if (rank > score) {
                        best = e;
                        score = rank;
                        dir = r % 3 == 0   ? (x > y ? 1 : -1)
                              : r % 3 == 1 ? (x < y ? 1 : -1)
                                           : (rng() & 1 ? 1 : -1);
                    }
                }
                if (!dir || best < 0 || !f.mark(best, dir) || !f.propagate()) {
                    failed++;
                    break;
                }
                swap(list[begin], list[begin + rng() % (list.size() - begin)]);
            }
        }
        f.restore(level);
        return false;
    }
};
