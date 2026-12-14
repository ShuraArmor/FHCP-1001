#pragma once
#include <bits/stdc++.h>
using namespace std;
using Tm = chrono::steady_clock;
struct Routes {
    using Pair = array<int, 2>;
    int n;
    vector<Pair> adj[2];
    vector<int> flip;
    void init(int m) {
        n = m;
        flip.assign(m * 6, -1);
        for (auto &a : adj)
            a.assign(m * 6, {-1, -1});
    }
    bool link(int i, int j) {
        if (i / 6 == j / 6)
            return true;
        for (auto &t : adj[0][i])
            if (t < 0) {
                t = j;
                for (auto &u : adj[1][j])
                    if (u < 0) {
                        u = i;
                        return true;
                    }
                return false;
            }
        return false;
    }
    Routes fold() const {
        vector<int> map(n * 6, -1);
        int k = 0;
        for (int i = 0; i < n * 6; i++)
            if (flip[i] / 6 > i / 6)
                map[flip[i]] = map[i] = k++;
        Routes out;
        out.init(n / 2);
        for (int i = 0; i < 6 * n; i++)
            if (i < flip[i])
                for (int j : adj[0][i])
                    if (j >= 0)
                        out.link(map[i], map[j]);
        return out;
    }
};
