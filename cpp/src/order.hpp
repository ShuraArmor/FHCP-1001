#pragma once
#include "field.hpp"
// Reduced graph. Fixed paths are represented by one required link between their endpoints.
struct Link {
    int a, b, edge;
};
struct Reduced {
    V id, vertices;
    vector<Link> links;
    int n;
    Reduced(const Field &f) : id(f.n, -1) {
        for (int i = 0; i < f.n; i++)
            if (f.used[i] < 2)
                id[i] = vertices.size(), vertices.push_back(i);
        n = vertices.size();
        for (int i : vertices)
            if (f.used[i] && i < f.peer[i])
                links.push_back({id[i], id[f.peer[i]], -1});
        for (int e = 0; e < f.m; e++)
            if (!f.val[e]) {
                auto [a, b] = f.g.E[e];
                links.push_back({id[a], id[b], e});
            }
    }
};
struct Order {
    int width = 0;
    V order, pos;
    vector<V> scope;
    Order(const Reduced &g, int cap, int seed = 0) {
        int n = g.n;
        pos.assign(n, -1);
        scope.resize(n);
        vector<unordered_set<int>> nbr(n);
        for (auto [a, b, e] : g.links) {
            nbr[a].insert(b);
            nbr[b].insert(a);
        }
        using Record = tuple<int, unsigned, int>;
        priority_queue<Record, vector<Record>, greater<Record>> q;
        mt19937 rng(seed);
        V stamps(n);
        auto offer = [&](int v) {
            int d = nbr[v].size();
            if (d > cap)
                return;
            int miss = 0;
            if ((seed % 3) != 1)
                for (int u : nbr[v])
                    for (int w : nbr[v])
                        if (u < w)
                            miss += !nbr[u].count(w);
            int cost = (seed % 3 == 2 ? miss * 40 + d : d * 64 + miss);
            q.emplace(cost, seed ? rng() % 8192 : 0, v);
        };
        for (int i = 0; i < n; i++)
            offer(i);
        while (!q.empty()) {
            auto [cost, rank, v] = q.top();
            q.pop();
            if (pos[v] >= 0 || int(nbr[v].size()) > cap)
                continue;
            int d = nbr[v].size();
            if (seed % 3 != 2 && d > cost / 64)
                continue;
            pos[v] = order.size();
            order.push_back(v);
            width = max(width, d);
            V &a = scope[v];
            a.assign(nbr[v].begin(), nbr[v].end());
            sort(a.begin(), a.end());
            for (int u : a) {
                nbr[u].erase(v);
                for (int w : a)
                    if (w != u)
                        nbr[u].insert(w);
                offer(u);
            }
        }
        if (int(order.size()) < n)
            width = cap + 1;
    }
};
