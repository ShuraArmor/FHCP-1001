#pragma once
#include "signals3.hpp"
#include "meet.hpp"
#include "pulse.hpp"
#include "compact.hpp"
#include <omp.h>
#ifndef LIMIT_MS
#define LIMIT_MS 200
#endif
struct Metrics {
    int wins = 0, imports = 0, lessons = 0;
};
V unpaired(const Field &x, Clock::time_point start, Metrics &stats) {
    auto until = start + chrono::milliseconds(LIMIT_MS - 17);
    auto bus = make_unique<Exchange>();
    atomic<bool> done{false};
    V result;
    int received = 0, lessons = 0;
#pragma omp parallel for num_threads(5) schedule(static, 1) reduction(+ : received, lessons)
    for (int k = 0; k < 5; k++) {
        Cubic y(x, 123 + 27 * k, k);
        y.shorten = (k > 1);
#ifndef ISOLATE
        y.bus = bus.get();
        y.lane = k;
#endif
        V path = y.run(until, &done);
        received += y.received;
        lessons += y.conflicts;
        if (!path.empty() && !done.exchange(true))
            result = move(path);
    }
    stats.wins += !result.empty();
    stats.imports += received;
    stats.lessons += lessons;
    return result;
}
// At a wide junction, the order of imported clauses can dominate the solve.
// Pause at fixed conflict counts, then import each worker's complete batch
// in lane order. The same five searches run even with fewer OpenMP threads.
V batchedSearch(const Field &x, Clock::time_point until, Metrics &stats, const vector<V> &rules,
                int seedOffset) {
    auto bus = make_unique<Exchange>();
    array<unique_ptr<Signal>, 5> workers;
    atomic<bool> done{false};
    V result;
    constexpr int modes[] = {1, 3, 0, 1, 2};
    // Four geometric restart intervals, then an independent search with the
    // imported rules. Leave time for the original asynchronous portfolio.
    constexpr int independentBudget = 6400;
    constexpr int rounds[] = {80, 100, 125, 156, independentBudget};
    int limit = 0;
    for (int step : rounds) {
        if (done || Clock::now() >= until)
            break;
        limit += step;
#pragma omp parallel for num_threads(5) schedule(static, 1)
        for (int k = 0; k < 5; k++) {
            auto &worker = workers[k];
            if (!worker) {
                worker = make_unique<Signal>(x, (k == 4 ? 183 : 123) + seedOffset, modes[k]);
                worker->shorten = k == 2 || k == 3;
                if (k != 3)
                    for (const auto &rule : rules)
                        worker->add(rule);
                worker->bus = bus.get();
                worker->lane = k;
            }
            auto path = worker->run(until, &done, limit, false);
            if (!path.empty() && !done.exchange(true))
                result = move(path);
        }
        if (done || step == independentBudget)
            break;
        for (auto &worker : workers) {
            if (worker->conflicts < limit)
                return {};
            worker->undo(0);
            if (!worker->collect())
                return {};
        }
    }
    for (auto &worker : workers)
        if (worker) {
            stats.imports += worker->received;
            stats.lessons += worker->conflicts;
        }
    stats.wins += !result.empty();
    return result;
}

V cooperate(const Field &x, int high, Clock::time_point start, Metrics &stats) {
    auto until = start + chrono::milliseconds(LIMIT_MS - 17);
    atomic<bool> done{false};
    V result;
    // The wider networks skip Meet. Prioritize pairs there if many forced
    // path endpoints participate in two-path subtours.
    if (high > 12) {
        auto pairs = Signal::pairs(x);
        const auto endpoints = count(x.used.begin(), x.used.end(), 1);
        const double density = endpoints ? double(pairs.size()) / endpoints : 0.0;
        // The denser band uses the Python solver's threshold. Both seed
        // schedules are fixed for the entire band, regardless of graph labels.
        if (density >= 0.38) {
            const int offset = density > 0.45 ? 0 : 8 * 27;
            if (auto path = batchedSearch(x, until, stats, pairs, offset); !path.empty())
                return path;
            if (Clock::now() >= until)
                return {};
        }
    }
    auto rules = Signal::shortloops(x, 5);
    auto bus = make_unique<Exchange>();
    unique_ptr<Compact> z;
    if (high == 4)
        z = make_unique<Compact>(x);
    int received = 0, lessons = 0;
#pragma omp parallel for num_threads(5) schedule(static, 1) reduction(+ : received, lessons)
    for (int lane = 0; lane < 5; lane++) {
        V path;
        if (lane == 4 && z && z->valid && z->regions > 18) {
            Field reduced(z->small);
            if (reduced.propagate() && !count(reduced.val.begin(), reduced.val.end(), -1)) {
                Signal y(reduced, 123, 2);
                y.shorten = true;
                for (auto &c : z->rules)
                    y.add(c);
                if (!y.run(until, &done).empty())
                    path = z->expand(y);
                lessons += y.conflicts;
            }
        } else if (lane == 4 && high <= 12) {
            Field b(x);
            Meet m(b, 45);
            m.cancel = &done;
            m.until = until;
            int cap = high <= 4 ? min(11500, int(10500000.0 / x.n)) : 3300;
            if (m.build(16) && m.solve2(cap, high <= 4 ? 1 : 0, 3))
                path = b.tour();
        }
        if (path.empty() && !done.load() && Clock::now() < until) {
            int mode[] = {1, 3, 0, 1, 2};
            Signal y(x, lane == 4 ? 183 : 123, mode[lane]);
            if (lane != 3)
                for (const V &c : rules)
                    y.add(c);
            y.shorten = (lane == 2 || lane == 3);
#ifndef ISOLATE
            y.bus = bus.get();
            y.lane = lane;
#endif
            path = y.run(until, &done);
            received += y.received;
            lessons += y.conflicts;
        }
        if (!path.empty() && !done.exchange(true))
            result = move(path);
    }
    stats.wins += !result.empty();
    stats.imports += received;
    stats.lessons += lessons;
    return result;
}
