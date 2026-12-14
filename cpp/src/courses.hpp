#pragma once
#include "transit.hpp"
#include "periods.hpp"
#include <omp.h>

// Assemble a regional tour from a validated pair of complementary permutations.
struct Courses {
    const Routes &r;
    const PeriodPlan &plan;
    const int n, m;
    V part;
    vector<V> periods, components;
    vector<pair<int, V>> modes;
    int trials = 0;
    Courses(const Routes &src, const PeriodPlan &plan)
        : r(src), plan(plan), n(src.n), m(6 * n), part(m, -1) {}

    bool partition() {
        V seen(m);
        for (int x = 0; x < m; x++)
            if (!seen[x]) {
                V a;
                for (int j = x; !seen[j]; j = plan.primary[j])
                    a.push_back(j), seen[j] = 1;
                if (int(a.size()) != plan.pLength)
                    return false;
                periods.push_back(a);
            }
        return true;
    }

    bool buildModes(Tm::time_point until) {
        V queue;
        for (int x = 0; x < m; x++)
            if (part[x] < 0) {
                if (components.size() >= 15)
                    return false;
                int i = components.size();
                queue = {x};
                part[x] = i;
                for (int j = 0; j < int(queue.size()); j++) {
                    int v = queue[j];
                    auto add = [&](int u) {
                        if (part[u] < 0)
                            part[u] = i, queue.push_back(u);
                    };
                    add(plan.primary[v]);
                    for (int h = v / 6 * 6; h < v / 6 * 6 + 6; h++)
                        add(h);
                }
                if (queue.size() > 120)
                    return false;
                components.push_back(queue);
                // All full-period covers of this component.
                V used(n), a;
                // Short periods can give exponentially many component covers.
                const size_t base = modes.size();
                bool aborted = false;
                auto rec = [&](auto &&self) -> void {
                    if (aborted || Tm::now() >= until) {
                        aborted = true;
                        return;
                    }
                    int v = -1;
                    for (int u : queue)
                        if (!used[u / 6]) {
                            v = u / 6;
                            break;
                        }
                    if (v < 0) {
                        if (modes.size() - base >= 4096)
                            aborted = true;
                        else
                            modes.emplace_back(i, a);
                        return;
                    }
                    for (int start = 6 * v; start < 6 * v + 6; start++) {
                        int old = a.size(), w = start;
                        while (!used[w / 6]) {
                            used[w / 6] = 1;
                            a.push_back(w);
                            w = plan.primary[w];
                        }
                        if (w == start)
                            self(self);
                        while (int(a.size()) > old) {
                            used[a.back() / 6] = 0;
                            a.pop_back();
                        }
                    }
                };
                rec(rec);
                if (aborted)
                    return false;
            }
        return true;
    }

    // Relax selected components while preserving plan.primary on the rest.
    V flexible(Tm::time_point until) {
        int h = components.size();
        if (h > 15)
            return {};
        Sea sea(r, 1);
        vector<pair<int, int>> ranked;
        for (int mask = 1; mask < 1 << h; mask++) {
            if ((mask & 127) == 0 && Tm::now() >= until)
                return {};
            int count = __builtin_popcount(mask), size = 0;
            for (int i = 0; i < h; i++)
                if (mask >> i & 1)
                    size += components[i].size() / 6;
            int touched = 0, inside = 0, links = 0;
            for (auto &t : plan.triples) {
                int nb = 0;
                for (int x : t)
                    nb |= 1 << part[x];
                if (__builtin_popcount(nb & mask) >= 2) {
                    touched |= nb & mask;
                    links++;
                }
                if (!(nb & ~mask) && __builtin_popcount(nb) >= 2)
                    inside++;
            }
            if (touched != mask)
                continue;
            int score = 10000 * abs(2 * size - n) + 1000 * abs(2 * count - h) - inside * 2 - links;
            ranked.emplace_back(score, mask);
        }
        sort(ranked.begin(), ranked.end());
        V ans;
        atomic<bool> done{false};
        int calls = 0;
#pragma omp parallel for num_threads(5) schedule(dynamic, 1) reduction(+ : calls)
        for (int j = 0; j < int(ranked.size()); j++) {
            if (done || Tm::now() >= until)
                continue;
            auto stop = min(until, Tm::now() + chrono::milliseconds(1350));
            int mask = ranked[j].second;
            calls++;
            Waves y(m, 123, 2);
            sea.init(y);
            Vessel v(r);
            for (int i = 0; i < m; i++)
                if (!(mask >> part[i] & 1))
                    y.add({2 * i + 1, 2 * plan.primary[i]});
            for (auto &[k, form] : modes)
                if (mask >> k & 1) {
                    V ban;
                    for (int x : form)
                        ban.push_back(2 * x + 1);
                    y.add(ban);
                }
            if (v.solve(y, stop, &done) && !done.exchange(true))
                ans = move(v.path);
        }
        trials = calls;
        return ans;
    }

    // Each three-way switch joins three disjoint plan.primary orbits into one.
    V join(Tm::time_point until) {
        int h = periods.size();
        V ix(m), use(h), busy(n), next = plan.primary, ans;
        for (int i = 0; i < h; i++)
            for (int x : periods[i])
                ix[x] = i;
        auto change = [&](int j, int d) {
            use[j] += d;
            for (int x : periods[j])
                busy[x / 6] += d;
        };
        auto legal = [&](int j) {
            bool ok = true;
            for (int x : periods[j])
                if (++busy[x / 6] > 1)
                    ok = false;
            for (int x : periods[j])
                --busy[x / 6];
            return ok;
        };
        vector<V> link(h);
        V valid(h);
        for (int i = 0; i < h; i++)
            valid[i] = legal(i);
        for (int j = 0; j < int(plan.triples.size()); j++) {
            auto &t = plan.triples[j];
            bool ok = true;
            for (int x : t) {
                int i = ix[x];
                if (!legal(i))
                    ok = false;
                change(i, 1);
            }
            for (int x : t)
                change(ix[x], -1);
            if (ok)
                for (int x : t)
                    link[ix[x]].push_back(j);
        }
        int start = -1, low = INT_MAX;
        for (int i = 0; i < n; i++) {
            int score = 0;
            for (int k = i * 6; k < i * 6 + 6; k++)
                if (valid[ix[k]])
                    score += link[ix[k]].size();
            if (score < low)
                start = 6 * i, low = score;
        }
        unordered_set<string> known;
        auto rec = [&](auto &&self, int num) -> bool {
            if (Tm::now() > until || known.size() > 200000)
                return false;
            // A variable period can produce more than 256 orbits.
            string key((h + 7) / 8, 0);
            for (int i = 0; i < h; i++)
                if (use[i])
                    key[i / 8] |= char(1 << (i % 8));
            if (!known.insert(key).second)
                return false;
            if (num * plan.pLength == n) {
                V path;
                int u = -1;
                for (int i = 0; i < h; i++)
                    if (use[i]) {
                        u = periods[i][0];
                        break;
                    }
                int v = u;
                do {
                    path.push_back(v);
                    v = next[v];
                } while (v != u && int(path.size()) < n);
                if (v == u && int(path.size()) == n) {
                    ans = move(path);
                    return true;
                }
                return false;
            }
            for (int i = 0; i < h; i++)
                if (use[i])
                    for (int j : link[i]) {
                        auto &t = plan.triples[j];
                        bool ok = true;
                        for (int x : t)
                            if (ix[x] != i && !legal(ix[x]))
                                ok = false;
                        if (!ok)
                            continue;
                        for (int x : t) {
                            if (ix[x] != i)
                                change(ix[x], 1);
                            next[x] = plan.complement[x];
                        }
                        if (self(self, num + 2))
                            return true;
                        for (int x : t) {
                            if (ix[x] != i)
                                change(ix[x], -1);
                            next[x] = plan.primary[x];
                        }
                    }
            return false;
        };
        for (int k = start; k < start + 6; k++)
            if (valid[ix[k]]) {
                change(ix[k], 1);
                if (rec(rec, 1))
                    break;
                change(ix[k], -1);
            }
        trials = known.size();
        return ans;
    }

    V solve(Tm::time_point until) {
        if (!partition())
            return {};
        // Every three-way switch removes two cycles. Even covers need broken orbits.
        if (n % plan.pLength == 0 && (n / plan.pLength) % 2) {
            auto a = join(until);
            if (!a.empty())
                return a;
        }
        if (!buildModes(until))
            return {};
        return flexible(until);
    }
};
