// CPU-only checks of the shared clause store and the five-lane search.
#include "../cpp/src/pool.hpp"
#include "../cpp/src/districts.hpp"

// Compare unit propagation and backtracking with a truth table. Include
// binary clauses and longer ones where the watched positions must move.
void checkFormulas() {
    mt19937 rng(2468);
    constexpr int n = 6;
    for (int trial = 0; trial < 200; ++trial) {
        vector<V> clauses;
        Waves sat(n, 42, trial % 4);
        for (int i = 0; i < 15 + trial % 24; ++i) {
            V variables(n);
            iota(variables.begin(), variables.end(), 0);
            shuffle(variables.begin(), variables.end(), rng);
            V c;
            int size = 2 + rng() % 3;
            for (int j = 0; j < size; ++j)
                c.push_back(2 * variables[j] + int(rng() % 2));
            clauses.push_back(c);
            sat.add(c);
        }
        auto accepts = [&](const V &model) {
            for (const auto &c : clauses)
                if (none_of(c.begin(), c.end(), [&](int l) { return model[l / 2] == (l & 1); }))
                    return false;
            return true;
        };
        bool feasible = false;
        for (int mask = 0; mask < (1 << n); ++mask) {
            V model(n);
            for (int i = 0; i < n; ++i)
                model[i] = (mask >> i) & 1;
            if (accepts(model)) {
                feasible = true;
                break;
            }
        }
        V model = sat.run(Clock::now() + chrono::seconds(1));
        assert(feasible == !model.empty());
        assert(model.empty() || accepts(model));
    }
}

// Each degree-two middle vertex forces a three-vertex path. Every pair of
// paths has exactly one way of closing a premature four-endpoint loop.
void checkPairs() {
    constexpr int paths = 16;
    G g{};
    g.n = 3 * paths;
    g.adj.resize(g.n);
    auto link = [&](int u, int v) {
        g.adj[u].push_back(g.m);
        g.adj[v].push_back(g.m++);
        g.E.emplace_back(u, v);
    };
    for (int i = 0; i < paths; ++i) {
        link(3 * i, 3 * i + 1);
        link(3 * i + 1, 3 * i + 2);
        for (int j = 0; j < paths; ++j)
            if (i != j)
                link(3 * i + 2, 3 * j);
    }
    Field x(g);
    assert(x.propagate());
    auto rules = Signal::pairs(x);
    assert(rules.size() == paths * (paths - 1) / 2);
    for (const V &c : rules) {
        assert(c.size() == 2 && (c[0] & 1) && (c[1] & 1));
        auto [a, b] = g.E[c[0] / 2];
        auto [u, v] = g.E[c[1] / 2];
        assert(x.peer[a] == v && x.peer[b] == u);
    }
    Metrics stats;
    assert(batchedSearch(x, Clock::now(), stats, rules, 0).empty());
    auto tour = batchedSearch(x, Clock::now() + chrono::seconds(2), stats, rules, 0);
    assert(int(tour.size()) == g.n && int(set<int>(tour.begin(), tour.end()).size()) == g.n);
    for (int i = 0; i < g.n; ++i) {
        int u = tour[i], v = tour[(i + 1) % g.n];
        assert(any_of(g.adj[u].begin(), g.adj[u].end(), [&](int e) { return g.nb(u, e) == v; }));
    }
}
// Supply already reduced cubic districts. Two K4-minus-edge blocks have a
// forced two-wire cut. A triangular prism has three possible boundary pairs.
void checkBorder(int width, bool locked) {
    int size = width == 2 ? 4 : 3;
    G g{};
    g.n = 2 * size;
    g.adj.resize(g.n);
    Field x(g);
    Districts net(x);
    net.areas.resize(2);
    net.area.resize(g.n);
    net.blocks.resize(2);
    for (int v = 0; v < g.n; ++v) {
        net.region[v] = v;
        net.area[v] = v / size;
        net.areas[v / size].push_back(v);
    }
    auto wire = [&](int u, int v, bool required) {
        int id = net.wires.size();
        net.adj[u].push_back(id);
        net.adj[v].push_back(id);
        net.wires.push_back({u, v, required ? -1 : id});
    };
    for (int base : {0, size})
        for (int i = 0; i < size; ++i)
            for (int j = 0; j < i; ++j)
                if (width == 3 || i != 1)
                    wire(base + i, base + j, false);
    for (int i = 0; i < width; ++i)
        wire(i, i + size, locked && i == 0);
    net.options(0, Clock::now() + chrono::seconds(1));
    auto &b = net.blocks[0];
    assert(int(b.border.size()) == width);
    assert(int(b.choices.size()) == (width == 2 ? 1 : 3));
    for (const auto &choice : b.choices)
        assert(count_if(choice.cc.begin(), choice.cc.end(), [](int v) { return v != 0; }) == 2);
}
int main() {
    checkFormulas();
    checkPairs();
    checkBorder(2, false);
    checkBorder(2, true);
    checkBorder(3, false);
}
