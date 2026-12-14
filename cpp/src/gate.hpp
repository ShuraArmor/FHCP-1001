#pragma once
#include "field.hpp"
bool gate(Field &f, int threshold, int slack) {
    const G &g = f.g;
    V yes(g.n, -1);
    for (int v = 0; v < g.n; v++)
        if (int(g.adj[v].size()) >= threshold) {
            for (int e : g.adj[v])
                yes[g.nb(v, e)] = v;
            V remove;
            for (int e : g.adj[v])
                if (!f.val[e]) {
                    int u = g.nb(v, e), outside = 0;
                    for (int j : g.adj[u])
                        if (g.nb(u, j) != v && yes[g.nb(u, j)] != v)
                            outside++;
                    if (outside <= slack)
                        remove.push_back(e);
                }
            if (int(remove.size()) > f.freec[v] + f.used[v] - 2)
                continue;
            for (int e : remove)
                if (!f.mark(e, -1))
                    return false;
        }
    return f.propagate();
}
