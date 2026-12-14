#pragma once
#include "motif.hpp"
struct Meet : Motif {
    using Motif::Motif;
    const atomic<bool> *cancel = nullptr;
    chrono::steady_clock::time_point until = chrono::steady_clock::time_point::max();
    bool update(int i, Mask w) {
        if (!w)
            return false;
        return tiles[i].live == w || choose(i, w);
    }
    bool solve2(int cap, int mode, int breadth, int depth = 0) {
        if (attempts > cap || depth >= 512 ||
            (cancel && (cancel->load() || chrono::steady_clock::now() > until)))
            return false;
        vector<pair<int, int>> sorted;
        for (int j = 0; j < int(tiles.size()); j++) {
            int m = bits(tiles[j].live);
            if (m == 1)
                continue;
            int score = int(rng() % 64);
            if (mode == 0)
                score += int(tiles[j].verts.size()) * 1000 - m * 65;
            if (mode == 1)
                score += -m * 1000 + int(tiles[j].verts.size()) * 65;
            if (mode == 2)
                score += m * 100;
            if (mode == 3)
                score += weight[j] * 256 - m * 64;
            sorted.emplace_back(-score, j);
        }
        if (sorted.empty())
            return !f.tour().empty();
        int k = min(int(sorted.size()), breadth);
        partial_sort(sorted.begin(), sorted.begin() + k, sorted.end());
        int lo = 0, win = -1;
        vector<pair<int, Mask>> cand;
        vector<Mask> unioned(tiles.size());
        for (int j = 0; j < k; j++) {
            int i = sorted[j].second;
            int a = f.undo.size(), b = restore.size();
            fill(unioned.begin(), unioned.end(), 0);
            vector<pair<int, Mask>> valid;
            int total = 0;
            for (Mask s = tiles[i].live; s; s &= s - 1) {
                if (++attempts > cap)
                    return false;
                if (choose(i, s & -s)) {
                    int impact = int(f.undo.size()) - a;
                    valid.emplace_back(-impact, s & -s);
                    total += impact;
                    for (int v = 0; v < int(tiles.size()); v++)
                        unioned[v] |= tiles[v].live;
                }
                reset(a, b);
            }
            if (valid.empty()) {
                weight[i] += 2;
                return false;
            }
            for (int v = 0; v < int(tiles.size()); v++)
                if ((tiles[v].live & ~unioned[v])) {
                    if (!update(v, tiles[v].live & unioned[v]))
                        return false;
                }
            if (int(restore.size()) != b)
                return solve2(cap, mode, breadth, depth + 1);
            int gain = (total * 1000) / (valid.size() * valid.size());
            if (gain > lo) {
                lo = gain;
                win = i;
                cand.swap(valid);
            }
        }
        if (win < 0)
            return false;
        int a = f.undo.size(), b = restore.size();
        sort(cand.begin(), cand.end());
        for (auto [score, s] : cand) {
            if (choose(win, s) && solve2(cap, mode, breadth, depth + 1))
                return true;
            reset(a, b);
            if (attempts >= cap)
                return false;
        }
        weight[win]++;
        return false;
    }
};
