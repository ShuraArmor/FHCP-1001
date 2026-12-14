#pragma once
#include "field.hpp"

// A binary clause always watches the same two literals. Cache its partner
// inline. Longer clauses must keep the original watch update order because
// it affects which conflict the solver processes first.
class Clauses {
    struct Watch {
        int id, other;
    };
    vector<vector<Watch>> watch;

  protected:
    vector<V> clauses;
    explicit Clauses(int variables) : watch(2 * variables) {}

    // Both solvers use the same literal encoding and trail interface.
    template <class Solver> int propagateLiteral(int literal, Solver &solver) {
        auto &list = watch[literal];
        for (size_t j = 0; j < list.size();) {
            auto [id, partner] = list[j];
            if (partner >= 0 && !solver.no(partner)) {
                if (!solver.yes(partner))
                    solver.setlit(partner, id);
                ++j;
                continue;
            }
            // Even for binary conflicts the order in the explanation matters.
            auto &c = clauses[id];
            if (c[0] == (literal ^ 1))
                swap(c[0], c[1]);
            const int other = c[0];
            if (solver.yes(other)) {
                ++j;
                continue;
            }
            size_t k = 2;
            while (k < c.size() && solver.no(c[k]))
                ++k;
            if (k < c.size()) {
                swap(c[1], c[k]);
                watch[c[1] ^ 1].push_back({id, -1});
                list[j] = list.back();
                list.pop_back();
                continue;
            }
            if (solver.no(other))
                return id;
            solver.setlit(other, id);
            ++j;
        }
        return -1;
    }

  public:
    int add(V c) {
        int id = clauses.size();
        if (c.size() > 1) {
            watch[c[0] ^ 1].push_back({id, c.size() == 2 ? c[1] : -1});
            watch[c[1] ^ 1].push_back({id, c.size() == 2 ? c[0] : -1});
        }
        clauses.push_back(move(c));
        return id;
    }
};
