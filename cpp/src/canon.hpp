#pragma once
#include "chain.hpp"
struct Labels {
    using Row = array<int, 11>;
    const Routes &r;
    int m;
    Labels(const Routes &r) : r(r), m(6 * r.n) {}
    vector<int> colors(int root = -1, int dir = 0) {
        vector<int> c(m, 1), p(m);
        if (root >= 0)
            c[root] = 2;
        vector<Row> key(m);
        iota(p.begin(), p.end(), 0);
        int n = root < 0 ? 1 : 2;
        for (int t = 0; t < 48; t++) {
            for (int j = 0; j < m; j += 6) {
                int a[6];
                copy_n(c.data() + j, 6, a);
                sort(a, a + 6);
                for (int i = j; i < j + 6; i++) {
                    Row &q = key[i];
                    q[0] = c[i];
                    copy_n(a, 6, q.data() + 1);
                    for (int d : {0, 1}) {
                        auto [u, v] = r.adj[dir ^ d][i];
                        int x = u < 0 ? 0 : c[u], y = v < 0 ? 0 : c[v];
                        q[7 + d * 2] = min(x, y);
                        q[8 + d * 2] = max(x, y);
                    }
                }
            }
            sort(p.begin(), p.end(), [&](int a, int b) { return key[a] < key[b]; });
            int k = 0, last = -1;
            for (int i : p) {
                if (last < 0 || key[last] != key[i])
                    k++;
                c[i] = k;
                last = i;
            }
            if (n == k || k == m)
                break;
            n = k;
        }
        return c;
    }
    vector<int> anchors(int dir = 0) {
        vector<int> c = colors(-1, dir), a;
        int k = *min_element(c.begin(), c.end());
        for (int i = 0; i < m; i++)
            if (c[i] == k)
                a.push_back(i);
        return a;
    }
    bool involution(vector<int> &f) {
        auto a = anchors();
        if (a.size() < 2 || a.size() > 12)
            return false;
        auto c = colors(a[0]);
        if (*max_element(c.begin(), c.end()) != m)
            return false;
        f.resize(m);
        for (int root : a)
            if (root != a[0]) {
                auto y = colors(root);
                vector<int> ix(m + 1);
                if (*max_element(y.begin(), y.end()) != m)
                    continue;
                for (int i = 0; i < m; i++)
                    ix[y[i]] = i;
                for (int i = 0; i < m; i++)
                    f[i] = ix[c[i]];
                bool ok = true;
                for (int i = 0; i < m; i++) {
                    if (f[f[i]] != i || f[i] / 6 == i / 6 || f[i] / 6 != f[i / 6 * 6] / 6) {
                        ok = false;
                        break;
                    }
                    for (int j : r.adj[0][i])
                        if (j >= 0) {
                            auto [u, v] = r.adj[0][f[i]];
                            if (u != f[j] && v != f[j])
                                ok = false;
                        }
                    if (!ok)
                        break;
                }
                if (ok)
                    return true;
            }
        return false;
    }
    bool canonical(Routes &out, vector<int> &order, int &reverse) {
        vector<int> best;
        for (int d : {0, 1}) {
            auto a = anchors(d);
            if (a.size() > 12)
                return false;
            // Equal colors need not imply an automorphism. Compare every
            // discrete rooting, including both orientations of the routes.
            for (int root : a) {
                auto c = colors(root, d);
                if (*max_element(c.begin(), c.end()) != m)
                    continue;
                vector<int> ix(m), p(m), lo(m / 6, m + 1);
                iota(p.begin(), p.end(), 0);
                for (int i = 0; i < m; i++)
                    lo[i / 6] = min(lo[i / 6], c[i]);
                sort(p.begin(), p.end(), [&](int x, int y) {
                    return make_pair(lo[x / 6], c[x]) < make_pair(lo[y / 6], c[y]);
                });
                for (int i = 0; i < m; i++)
                    ix[p[i]] = i;
                vector<int> serial;
                for (int i : p) {
                    auto [x, y] = r.adj[d][i];
                    x = x < 0 ? m : ix[x];
                    y = y < 0 ? m : ix[y];
                    serial.push_back(min(x, y));
                    serial.push_back(max(x, y));
                }
                if (best.empty() || serial < best) {
                    best = serial;
                    order = p;
                    reverse = d;
                }
            }
        }
        if (best.empty())
            return false;
        out.init(m / 6);
        for (int i = 0; i < 2 * m; i++)
            if (best[i] != m && !out.link(i / 2, best[i]))
                return false;
        return true;
    }
};
