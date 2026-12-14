// No CUDA dependency. Read two successors per state from a synthetic network.
#include "../cpp/src/courses.hpp"

int main() {
    int n, limit;
    while (cin >> n >> limit) {
        Routes net;
        net.init(n);
        for (int i = 0; i < 6 * n; ++i) {
            int a, b;
            if (!(cin >> a >> b) || !net.link(i, a) || !net.link(i, b))
                return 1;
        }
        int length = 0, ret = 0;
        V p, b;
        vector<V> triples;
        PeriodSearch search(net, Tm::now() + chrono::seconds(5));
        if (!search.discover(p, b, triples, length, ret, limit)) {
            cout << "0 0\n";
            continue;
        }
        // Exercise the consumer too. These networks admit exactly one visit
        // per region and none of their region counts is a multiple of ten.
        Courses solver(net);
        V path = solver.solve(Tm::now() + chrono::seconds(5));
        if (solver.pLength != length || solver.bReturn != ret || int(path.size()) != n)
            return 2;
        V seen(n);
        for (int i = 0; i < n; ++i) {
            int v = path[i], w = path[(i + 1) % n];
            if (v < 0 || v >= 6 * n || seen[v / 6]++)
                return 3;
            if (net.adj[0][v][0] != w && net.adj[0][v][1] != w)
                return 4;
        }
        cout << length << " " << ret << "\n";
    }
}
