#pragma once
#include "search.hpp"
struct Twin {
    const atomic<bool> *cancel = nullptr;
    Field &f;
    V z, seen;
    vector<int> history;
    int singles = 0, doublehits = 0, checks = 0;
    Twin(Field &f) : f(f), z(f.m), seen(f.m) {
        f.watch = true;
    }
    // Positive and negative copies report common consequences and complementary edges.
    bool test(int e, int stamp, int &force, int &score, int &dir) {
        checks++;
        int to = f.undo.size();
        int a, b;
        auto branch = [&](int s) {
            bool ok = f.mark(e, s) && f.propagate();
            f.work += int(f.undo.size()) - to;
            return ok;
        };
        bool p = branch(1);
        a = f.undo.size() - to;
        if (p)
            for (int j = to; j < int(f.undo.size()); j++) {
                int i = f.undo[j].e;
                z[i] = f.val[i] * stamp;
            }
        f.restore(to);
        bool q = branch(-1);
        b = f.undo.size() - to;
        history.clear();
        if (p && q)
            for (int j = to; j < int(f.undo.size()); j++) {
                int i = f.undo[j].e;
                if (z[i] == f.val[i] * stamp)
                    history.push_back(f.val[i] * (i + 1));
                if (z[i] == -f.val[i] * stamp)
                    seen[i] = force;
            }
        f.restore(to);
        if (!p && !q)
            return false;
        if (!p || !q) {
            history.push_back((p ? 1 : -1) * (e + 1));
            singles++;
        } else
            doublehits += history.size();
        for (int x : history)
            if (!f.mark(abs(x) - 1, x > 0 ? 1 : -1))
                return false;
        if (!history.empty() && !f.propagate())
            return false;
        score = (a + 2) * (b + 2);
        dir = a > b ? 1 : -1;
        return true;
    }
    bool run(int limit, int width, int seed, int factor = 1,
             Clock::time_point stop = Clock::time_point::max()) {
        mt19937 rng(seed);
        V list;
        for (int i = 0; i < f.m; i++)
            if (!f.val[i])
                list.push_back(i);
        shuffle(list.begin(), list.end(), rng);
        struct D {
            int h, e, s;
        };
        vector<D> trail;
        int stamp = 1, round = 1;
        bool ok = true;
        while (f.work < limit) {
            if (!ok) {
                if (trail.empty())
                    return false;
                D d = trail.back();
                trail.pop_back();
                f.restore(d.h);
                ok = f.mark(d.e, d.s) && f.propagate();
                continue;
            }
            int best = -1, top = -1, dir = 0, cnt = 0, j = 0;
            round++;
            for (int e : list) {
                if (f.val[e] || seen[e] == round)
                    continue;
                int score = 0, s = 1;
                if ((checks & 127) == 0 && (Clock::now() > stop || (cancel && cancel->load())))
                    return false;
                if (!test(e, ++stamp, round, score, s)) {
                    ok = false;
                    break;
                }
                if (f.work > limit)
                    return false;
                if (!f.val[e] && score > top) {
                    best = e;
                    top = score;
                    dir = s;
                }
                cnt += !history.empty();
                j++;
                if (j >= width && cnt * factor < j)
                    break;
            }
            if (!ok)
                continue;
            if (best < 0) {
                if (!cnt)
                    return !f.tour().empty();
                continue;
            }
            if (f.val[best] || cnt * factor >= j)
                continue;
            trail.push_back({int(f.undo.size()), best, -dir});
            ok = f.mark(best, dir) && f.propagate();
        }
        return false;
    }
};
