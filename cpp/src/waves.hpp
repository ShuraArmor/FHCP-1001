#pragma once
#include "clauses.hpp"
// SAT solver for regional transitions and connectivity constraints.
struct Waves : Clauses {
    using Time = chrono::steady_clock;
    int m;
    V level, reason, val, trail, cut, phase, seen;
    vector<double> activity;
    V heap, pos;
    bool more(int x, int y) {
        return activity[x] > activity[y] || (activity[x] == activity[y] && x > y);
    }
    void up(int i) {
        int j = pos[i];
        if (j < 0) {
            j = heap.size();
            heap.push_back(i);
        }
        while (j && more(i, heap[(j - 1) / 2])) {
            int a = heap[(j - 1) / 2];
            heap[j] = a;
            pos[a] = j;
            j = (j - 1) / 2;
        }
        heap[j] = i;
        pos[i] = j;
    }
    int pop() {
        int r = heap[0], i = heap.back();
        pos[r] = -1;
        heap.pop_back();
        if (heap.empty())
            return r;
        int j = 0, n = heap.size();
        while (2 * j + 1 < n) {
            int k = 2 * j + 1;
            if (k + 1 < n && more(heap[k + 1], heap[k]))
                k++;
            if (!more(heap[k], i))
                break;
            heap[j] = heap[k];
            pos[heap[j]] = j;
            j = k;
        }
        heap[j] = i;
        pos[i] = j;
        return r;
    }
    int head = 0, conflicts = 0, dec = 0, backs = 0, mode;
    double inc = 1;

    Waves(int m, int seed, int mode)
        : Clauses(m), m(m), level(m), reason(m), val(m, -1), phase(m), seen(m), activity(m),
          pos(m, -1), mode(mode) {
        mt19937 rng(seed);
        for (int i = 0; i < m; i++) {
            activity[i] = double(rng() % 100000) / 100000.;
            phase[i] = (mode & 1);
            up(i);
        }
    }
    void setlit(int l, int r) {
        int i = l / 2;
        assert(val[i] < 0);
        val[i] = l & 1;
        reason[i] = r;
        level[i] = cut.size();
        trail.push_back(l);
    }
    bool yes(int l) {
        return val[l / 2] == (l & 1);
    }
    bool no(int l) {
        return val[l / 2] == ((l & 1) ^ 1);
    }
    void undo(int d) {
        if (int(cut.size()) <= d)
            return;
        int to = cut[d];
        cut.resize(d);
        while (int(trail.size()) > to) {
            int i = trail.back() / 2;
            trail.pop_back();
            phase[i] = val[i];
            val[i] = -1;
            if (pos[i] < 0)
                up(i);
        }
        head = min(head, to);
    }
    int propagate() {
        while (head < int(trail.size())) {
            int l = trail[head++];
            if (int id = propagateLiteral(l, *this); id >= 0)
                return id;
        }
        return -1;
    }
    void bump(int i) {
        activity[i] += inc;
        if (pos[i] >= 0)
            up(i);
        if (activity[i] > 1e90) {
            inc *= 1e-90;
            heap.clear();
            fill(pos.begin(), pos.end(), -1);
            for (int j = 0; j < m; j++) {
                activity[j] *= 1e-90;
                if (val[j] < 0)
                    up(j);
            }
        }
    }
    bool learn(int conflict) {
        const V &c = clauses[conflict];
        int d = 0;
        for (int l : c)
            d = max(d, level[l / 2]);
        if (!d)
            return false;
        V learned = {-1};
        int pending = 0, back = 0;
        auto visit = [&](int l) {
            int i = l / 2;
            if (seen[i] || !level[i])
                return;
            seen[i] = 1;
            bump(i);
            if (level[i] == d)
                pending++;
            else {
                learned.push_back(l);
                if (level[i] > back)
                    back = level[i], swap(learned[1], learned.back());
            }
        };
        for (int l : c)
            visit(l);
        int j = trail.size();
        while (pending) {
            do {
                --j;
            } while (!seen[trail[j] / 2] || level[trail[j] / 2] != d);
            int l = trail[j], i = l / 2;
            seen[i] = 0;
            if (!--pending) {
                learned[0] = l ^ 1;
                break;
            }
            int r = reason[i];
            assert(r != -1);
            if (r < 0)
                visit(-2 - r);
            else
                for (int w : clauses[r])
                    if (w / 2 != i)
                        visit(w);
        }
        if (learned.size() > 2) {
            // Remove a premise only if every antecedent is already present,
            // follows recursively from the remaining premises or holds at root.
            V touched;
            auto covered = [&](auto &&self, int i, int depth) -> bool {
                if (depth > 10 || reason[i] == -1)
                    return false;
                auto check = [&](int j) {
                    if (!level[j] || seen[j] == 1)
                        return true;
                    if (seen[j] < 0)
                        return false;
                    bool ok = self(self, j, depth + 1);
                    seen[j] = ok ? 1 : -1;
                    touched.push_back(j);
                    return ok;
                };
                int r = reason[i];
                if (r < 0)
                    return check((-2 - r) / 2);
                for (int l : clauses[r])
                    if (l / 2 != i && !check(l / 2))
                        return false;
                return true;
            };
            V c = {learned[0]};
            back = 0;
            for (int k = 1; k < int(learned.size()); k++) {
                int l = learned[k], i = l / 2;
                if (covered(covered, i, 0))
                    continue;
                c.push_back(l);
                if (level[i] > back)
                    back = level[i], swap(c[1], c.back());
            }
            for (int i : touched)
                seen[i] = 0;
            for (int l : learned)
                seen[l / 2] = 0;
            learned.swap(c);
        }
        for (int l : learned)
            seen[l / 2] = 0;
        undo(back);
        const int unit = learned[0];
        setlit(unit, add(move(learned)));
        inc *= mode == 2 ? 1.015 : 1.045;
        return true;
    }
    V run(Time::time_point stop, const atomic<bool> *done = nullptr, int cap = 50000) {
        int next = 80, span = 80;
        while (conflicts < cap) {
            if (((dec + conflicts) & 31) == 0 && ((done && done->load()) || Time::now() >= stop))
                break;
            int id = propagate();
            if (id != -1) {
                conflicts++;
                if (!learn(id))
                    break;
                continue;
            }
            if (conflicts >= next && !cut.empty()) {
                undo(0);
                backs++;
                span = min(1500, span * 5 / 4);
                next = conflicts + span;
                continue;
            }
            while (!heap.empty() && val[heap[0]] >= 0)
                pop();
            if (heap.empty())
                return val;
            int i = pop();
            cut.push_back(trail.size());
            dec++;
            setlit(2 * i + phase[i], -1);
        }
        return {};
    }
};
