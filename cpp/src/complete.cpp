#include "orbit.hpp"
// Fixed policy. The engine always receives the graph alone. Each retry uses
// the same deterministic permutation generator for every input graph.
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    Device dev;
    ifstream in(argc > 1 ? argv[1] : "graphs.bin", ios::binary);
    G g;
    int hits = 0;
    auto begin = Clock::now();
    for (int i = 1; g.read(in, i); i++) {
        auto t = Clock::now();
        auto elapsed = [&]() { return chrono::duration<double, milli>(Clock::now() - t).count(); };
        vector<array<int, 3>> periods;
        V path;
        string branch;
        int attempts = 0, imports = 0, work = 0;
        mt19937 rng(20261213);
        while (attempts < 3 && elapsed() < 10500 && path.empty()) {
            Engine runner{dev, attempts};
            if (!attempts)
                path = runner.run(g);
            else {
                G h = g;
                V label(g.n), inv(g.n);
                iota(label.begin(), label.end(), 0);
                shuffle(label.begin(), label.end(), rng);
                for (int v = 0; v < g.n; v++)
                    inv[label[v]] = v;
                shuffle(h.E.begin(), h.E.end(), rng);
                h.adj.assign(h.n, {});
                for (int e = 0; e < h.m; e++) {
                    auto &[u, v] = h.E[e];
                    u = label[u];
                    v = label[v];
                    h.adj[u].push_back(e);
                    h.adj[v].push_back(e);
                }
                path = runner.run(h);
                for (int &x : path)
                    x = inv.at(x);
            }
            attempts++;
            imports += runner.stats.imports;
            work += runner.stats.lessons;
            branch = runner.branch;
            if (!path.empty())
                periods = move(runner.periods);
        }
        double ms = elapsed();
        hits += !path.empty() && ms <= 15000;
        cout << i << " " << branch << " " << fixed << setprecision(6) << ms << " " << attempts
             << " " << periods.size() << " " << imports << " " << work;
        for (auto [regions, length, ret] : periods)
            cout << " " << regions << " " << length << " " << ret;
        for (int v : path)
            cout << " " << v;
        cout << endl;
        if (i % 200 == 0 || i == 1001)
            cerr << i << " solved_within_15s=" << hits
                 << " s=" << chrono::duration<double>(Clock::now() - begin).count() << endl;
    }
}
