#pragma once
#include "rooms.hpp"
#include "canon.hpp"
#include "vessel.hpp"
struct Transit {
    RoomSet z;
    Routes all;
    V port, code;
    bool valid = false;
    Transit(const Field &f) : z(f), code(f.n, -1) {
        if (!z.valid)
            return;
        vector<V> groups(z.regions);
        for (int i = 0; i < f.n; i++)
            if (z.mate[i] >= 0 && !z.side[i])
                groups[z.mapto[i]].push_back(i);
        for (auto &list : groups) {
            if (list.size() != 6)
                return;
            for (int u : list) {
                code[u] = code[z.mate[u]] = port.size();
                port.push_back(u);
            }
        }
        all.init(z.regions);
        for (int i = 0; i < f.m; i++)
            if (!f.val[i]) {
                auto [u, v] = f.g.E[i];
                if (z.mapto[u] == z.mapto[v])
                    continue;
                if (z.side[u])
                    swap(u, v);
                if (code[u] < 0 || code[v] < 0 || !all.link(code[u], code[v]))
                    return;
            }
        valid = true;
    }
    V restore(const V &lifted) const {
        if (lifted.size() != size_t(all.n))
            return {};
        Field b(z.f);
        V used(all.n);
        for (int j = 0; j < all.n; j++) {
            int x = lifted[j], y = lifted[(j + 1) % all.n];
            if (used[x / 6]++)
                return {};
            int u = port[x], v = z.mate[port[y]];
            for (int h : z.inside[u])
                if (!b.mark(h / 2, 1))
                    return {};
            bool ok = false;
            for (int e : b.g.adj[u])
                if (b.g.nb(u, e) == v && !z.f.val[e]) {
                    if (!b.mark(e, 1))
                        return {};
                    ok = true;
                    break;
                }
            if (!ok)
                return {};
        }
        return b.tour();
    }
    V solve(Tm::time_point stop, int k, int &conflicts, int &scale) {
        if (!valid)
            return {};
        Routes q = all, r;
        V rep;
        auto a = Labels(all).anchors();
        if (a.size() == 4 && Labels(all).involution(all.flip)) {
            for (int i = 0; i < all.n * 6; i++)
                if (i < all.flip[i])
                    rep.push_back(i);
            q = all.fold();
        }
        V order;
        int rev = 0;
        if (!Labels(q).canonical(r, order, rev))
            return {};
        scale = r.n;
        Sea sea(r, 1);
        Waves y(r.n * 6, 123 + 1301 * k, k % 4);
        if (!sea.init(y))
            return {};
        Vessel v(r);
        if (!v.solve(y, stop)) {
            conflicts = y.conflicts;
            return {};
        }
        conflicts = y.conflicts;
        V path = v.path;
        for (int &w : path)
            w = order[w];
        if (rev)
            reverse(path.begin(), path.end());
        if (rep.empty())
            return restore(path);
        V lifted = {rep[path[0]]};
        for (int j = 1; j <= all.n; j++) {
            int w = rep[path[j % path.size()]], x = -1;
            for (int t : all.adj[0][lifted.back()])
                if (t == w || t == all.flip[w])
                    x = t;
            if (x < 0)
                return {};
            if (j < all.n)
                lifted.push_back(x);
            else if (x != lifted.front())
                return {};
        }
        return restore(lifted);
    }
};
