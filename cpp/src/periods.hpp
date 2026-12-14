#pragma once
#include "chain.hpp"
#include "waves.hpp"

struct PeriodPlan {
    V primary, complement;
    vector<V> triples;
    int pLength, bReturn;
};

// Each alternating six-cycle has two possible matchings. One orientation
// bit per triple chooses P. Flipping all the bits gives its complement B.
class PeriodSearch {
    using Deadline = Tm::time_point;
    using Orbits = vector<V>;
    static constexpr size_t maxOrbits = 65536;
    static constexpr int maxConflicts = 50000;
    const Routes &net;
    const int m;
    const Deadline until;
    V group, sign;
    int vars = 0;
    bool interrupted = false;

    bool orientTriples(vector<V> &triples) {
        for (const auto &rows : net.adj)
            for (auto row : rows)
                if (row[1] < 0 || row[0] == row[1])
                    return false;
        for (int i = 0; i < m; ++i) {
            if (group[i] >= 0)
                continue;
            V tri{i};
            group[i] = vars;
            for (size_t j = 0; j < tri.size(); ++j) {
                int a = tri[j], b = net.adj[0][a][sign[a]];
                int v = net.adj[1][b][0] ^ net.adj[1][b][1] ^ a;
                if (v == i)
                    break;
                if (group[v] >= 0 || tri.size() == 3)
                    return false;
                group[v] = vars;
                sign[v] = (net.adj[0][v][0] == b);
                tri.push_back(v);
            }
            if (tri.size() != 3)
                return false;
            triples.push_back(move(tri));
            ++vars;
        }
        return true;
    }

    // Visit each simple orbit once from its minimum state. A packed step
    // 2*x + bit records the tail and the required orientation of its triple.
    bool enumerate(int length, Orbits &out) {
        V state(vars, -1), seen(m), path;
        auto visit = [&](auto &&self, int start, int x) -> bool {
            seen[x] = 1;
            int g = group[x], old = state[g];
            for (int bit = 0; bit < 2; ++bit) {
                if (old >= 0 && old != bit)
                    continue;
                state[g] = bit;
                path.push_back(2 * x + bit);
                int v = net.adj[0][x][bit ^ sign[x]];
                if (int(path.size()) == length) {
                    if (v == start) {
                        if (out.size() >= maxOrbits)
                            return false;
                        out.push_back(path);
                    }
                } else if (v > start && !seen[v] && !self(self, start, v)) {
                    return false;
                }
                path.pop_back();
            }
            state[g] = old;
            seen[x] = 0;
            return true;
        };
        for (int i = 0; i < m; ++i)
            if (Tm::now() >= until || !visit(visit, i, i))
                return false;
        return true;
    }

    // Each orbit gets a selector. Selecting it fixes its direction bits.
    // Each tail needs support in both permutations, using the same bits.
    V choose(int length, int ret) {
        int total = vars + cache[length]->size();
        for (int d = 1; d <= ret; ++d)
            if (ret % d == 0)
                total += cache[d]->size();
        Waves sat(total, 42, 1);
        int aux = vars;
        for (int side = 0; side <= int(ret != 0); ++side) {
            vector<V> cover(m);
            for (int d = 1; d <= (side ? ret : length); ++d) {
                if (side ? ret % d != 0 : d != length)
                    continue;
                for (const V &orbit : *cache[d]) {
                    if ((aux & 255) == 0 && Tm::now() >= until) {
                        interrupted = true;
                        return {};
                    }
                    int selector = 2 * aux++;
                    for (int step : orbit) {
                        int x = step / 2, bit = (step & 1) ^ side;
                        cover[x].push_back(selector);
                        sat.add({selector + 1, 2 * group[x] + bit});
                    }
                }
            }
            for (auto &row : cover) {
                if (row.empty())
                    return {};
                int id = sat.add(row);
                if (row.size() == 1 && !sat.yes(row[0]))
                    sat.setlit(row[0], id);
            }
        }
        for (int i = 0; i < vars; ++i) {
            sat.activity[i] += 2;
            sat.up(i);
        }
        V model = sat.run(until, nullptr, maxConflicts);
        interrupted = Tm::now() >= until || sat.conflicts >= maxConflicts;
        return model;
    }

    // Validate actual cycles, including B orbits shorter than the common return.
    bool check(const V &perm, int bound, bool uniform) const {
        V seen(m);
        int order = 1;
        for (int x = 0; x < m; ++x) {
            if (seen[x])
                continue;
            int v = x, len = 0;
            while (!seen[v]) {
                seen[v] = 1;
                v = perm[v];
                ++len;
            }
            if (v != x || bound % len || (uniform && len != bound))
                return false;
            order = lcm(order, len);
        }
        return order == bound;
    }

  public:
    static constexpr int maxPeriod = 16, maxRegions = 300;
    // One cache per search. Only expose a plan after both permutations pass validation.
    static optional<PeriodPlan> discover(const Routes &routes, Deadline stop,
                                         int limit = maxPeriod) {
        if (routes.n < 1 || routes.n > maxRegions || limit < 1 || limit > maxPeriod ||
            Tm::now() >= stop)
            return nullopt;
        return PeriodSearch(routes, stop).findPlan(limit);
    }

  private:
    array<optional<Orbits>, maxPeriod + 1> cache;

    PeriodSearch(const Routes &routes, Deadline stop)
        : net(routes), m(6 * routes.n), until(stop), group(m, -1), sign(m) {}

    // First find the shortest uniform P. Then re-solve P jointly with B
    // for increasing common return times. Never pin the first P witness.
    optional<PeriodPlan> findPlan(int limit) {
        vector<V> triples;
        if (!orientTriples(triples))
            return nullopt;
        auto load = [&](int k) {
            if (cache[k])
                return true;
            return enumerate(k, cache[k].emplace());
        };
        int k = 1;
        for (; k <= limit; ++k) {
            if (m % k)
                continue;
            if (!load(k))
                return nullopt;
            if (int(cache[k]->size()) * k < m)
                continue;
            if (!choose(k, 0).empty())
                break;
            if (interrupted)
                return nullopt;
        }
        if (k > limit || interrupted)
            return nullopt;
        for (int t = 1; t <= limit; ++t) {
            int support = 0;
            for (int d = 1; d <= t; ++d)
                if (t % d == 0) {
                    if (!load(d))
                        return nullopt;
                    support += d * int(cache[d]->size());
                }
            if (support < m)
                continue;
            V model = choose(k, t);
            if (interrupted)
                return nullopt;
            if (model.empty())
                continue;
            V p(m), b(m);
            for (int i = 0; i < m; ++i) {
                int bit = sign[i] ^ model[group[i]];
                p[i] = net.adj[0][i][bit];
                b[i] = net.adj[0][i][bit ^ 1];
            }
            if (!check(p, k, true) || !check(b, t, false))
                return nullopt;
            return PeriodPlan{move(p), move(b), move(triples), k, t};
        }
        return nullopt;
    }
};
