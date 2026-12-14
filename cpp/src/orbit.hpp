#pragma once
#include "districts.hpp"
#include "sequence.hpp"
#include "twin.hpp"
#include "meet.hpp"
#include "gate.hpp"
#include "pool.hpp"
#include "courses.hpp"
struct Engine {
    Metrics stats;
    Device &dev;
    int attempt;
    explicit Engine(Device &d, int attempt = 0) : dev(d), attempt(attempt) {}
    Clock::time_point start;
    int width = 0, depth = 0, passes = 0, steps = 0, visits = 0, calls = 0;
    string branch;
    vector<array<int, 3>> periods;
    double elapsed() const {
        return chrono::duration<double, milli>(Clock::now() - start).count();
    }
    V tree(Field &f, bool quick = false) {
        Reduced r(f);
        for (int s : {0, 1, 2}) {
            Order o(r, 9, s);
            if (o.width > 9) {
                if (s == 0 && quick)
                    break;
                continue;
            }
            Plan p(r, o);
            depth = max(depth, p.depth);
            width = max(width, o.width);
            calls++;
            V tour = dev.region(f, r, p);
            if (!tour.empty())
                return tour;
            if (elapsed() > LIMIT_MS - 36)
                break;
        }
        return {};
    }
    V piece(G &a) {
        Field x(a);
        if (!x.propagate())
            return {};
        if (auto tour = x.tour(); !tour.empty())
            return tour;
        if (!count(x.used.begin(), x.used.end(), 0)) {
            int high = *max_element(x.freec.begin(), x.freec.end());
            if (high == 4) {
                Transit route(x);
                int work = 0, scale = 0;
                if (route.valid) {
                    const auto stop = start + chrono::milliseconds(LIMIT_MS - 75);
                    if (auto plan = PeriodSearch::discover(route.all, stop)) {
                        Courses courses(route.all, *plan);
                        if (auto path = route.restore(courses.solve(stop)); !path.empty()) {
                            periods.push_back({route.all.n, plan->pLength, plan->bReturn});
                            branch = "courses";
                            stats.lessons += courses.trials;
                            return path;
                        }
                    }
                }
                // A relabeling can produce the exact same reduced problem. Keep its
                // learned constraints until the attempt deadline instead of dropping
                // them on a second, shorter timer. Diversify any subsequent attempt.
                auto limit = start + chrono::milliseconds(LIMIT_MS - 50);
                if (auto p = route.solve(limit, 19 + attempt, work, scale); !p.empty()) {
                    branch = "transit";
                    stats.lessons += work;
                    return p;
                }
            }
            return cooperate(x, high, start, stats);
        }
        if (a.n >= 1000 && *max_element(x.freec.begin(), x.freec.end()) <= 3) {
            // Keep the GPU fast path when its boundary is narrow.
            Reduced r(x);
            Order o(r, 9, 0);
            if (o.width > 9) {
                Districts net(x);
                if (net.valid) {
                    auto end = start + chrono::milliseconds(LIMIT_MS - 40);
                    auto path = net.solveDistrict(end);
                    for (auto &b : net.blocks)
                        stats.lessons += b.conf;
                    if (!path.empty()) {
                        branch = "district";
                        return path;
                    }
                    // If local districts do not separate, use the whole switch
                    // network first. Keep time for the generic cubic fallback.
                    if (Clock::now() < end) {
                        int conflicts = 0;
                        auto stop = min(end, Clock::now() + chrono::milliseconds(1250));
                        path = net.solveConnected(stop, 123 + 27 * attempt, conflicts);
                        stats.lessons += conflicts;
                        if (!path.empty()) {
                            branch = "squares";
                            return path;
                        }
                    }
                }
                return unpaired(x, start, stats);
            }
        }
        if (auto tour = tree(x); !tour.empty())
            return tour;
        return {};
    }
    V regions(Field &f) {
        const G &g = f.g;
        Cuts c(g);
        if (c.parts.empty())
            return {};
        auto pieces = split(g, c);
        for (int i = 0; i < g.m; i++)
            if (c.group[i] >= 0)
                f.val[i] = 1;
        sort(pieces.begin(), pieces.end(), [](auto &a, auto &b) { return a.real > b.real; });
        for (auto &p : pieces)
            if (p.real > 1) {
                if (elapsed() > LIMIT_MS - 14)
                    return {};
                passes++;
                V path = piece(p.g);
                if (path.empty())
                    return {};
                for (int j = 0; j < int(path.size()); j++) {
                    int a = path[j], b = path[(j + 1) % path.size()];
                    bool ok = false;
                    for (int e : p.g.adj[a])
                        if (p.g.nb(a, e) == b) {
                            if (p.origin[e] >= 0)
                                f.val[p.origin[e]] = 1;
                            ok = true;
                            break;
                        }
                    if (!ok)
                        return {};
                }
            }
        return f.tour();
    }
    V run(const G &g) {
        dev.peak = dev.used = dev.trim = 0;
        start = Clock::now();
        Field f(g);
        if (!f.propagate()) {
            branch = "unknown";
            return {};
        }
        if (auto tour = f.tour(); !tour.empty()) {
            branch = "forced";
            return tour;
        }
        Sequence seq(g);
        if (!seq.edges.empty()) {
            V tour = dev.linear(g, seq.events, seq.edges);
            width = seq.width;
            branch = "linear";
            if (!tour.empty())
                return tour;
        }
        if (g.m > 2 * g.n &&
            any_of(g.adj.begin(), g.adj.end(), [](const V &v) { return v.size() >= 100; })) {
            // A reversible bias: a hub first abstains from edges to vertices
            // whose remaining neighbours all lie in its own neighbourhood.
            Field trial(f);
            if (gate(trial, 100, 0)) {
                branch = "hub";
                if (auto path = trial.tour(); !path.empty())
                    return path;
                if (auto path = tree(trial, true); !path.empty())
                    return path;
            }
            calls = 0;
        }
        if (count(f.used.begin(), f.used.end(), 0)) {
            branch = "region";
            if (auto tour = tree(f, true); !tour.empty())
                return tour;
            if (calls || elapsed() > LIMIT_MS - 55)
                return {};
        }
        branch = "split";
        return regions(f);
    }
};
