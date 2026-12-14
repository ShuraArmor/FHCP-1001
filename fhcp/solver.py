"""Structural dispatch, reconstruction and verification on the input graph."""

from time import perf_counter
from . import boundary
from .plans import sequence, region_plan
from .graph import Field, decompose
from .search import search


class Solver:
    """Reuse the GPU buffers across graphs. A failed branch means unknown."""

    def __init__(self, device="auto"):
        self.periods = []
        self.tables = None
        if device not in ("cpu", "auto", "cuda"):
            raise ValueError(device)
        if device != "cpu":
            from . import gpu

            if gpu.cuda.is_available():
                self.tables = gpu.Tables()
            elif device == "cuda":
                raise RuntimeError("CUDA requested but not available")
        self.device = "cuda" if self.tables else "cpu"

    def linear(self, g):
        """Return candidate edge IDs for the caller to check in its own graph."""
        seq = sequence(g)
        if seq is None:
            return
        steps, ids = seq
        if self.tables is not None:
            from .gpu import linear

            flags = linear(steps)
        else:
            flags = boundary.linear(steps)
        if flags is not None:
            return [e for e, take in zip(ids, flags, strict=True) if take]

    def tree(self, f, quick=False):
        for seed in range(1 if quick else 3):
            plan = region_plan(f, seed)
            if not plan:
                continue
            links, ops, _, _ = plan
            flags = self.tables.region(plan) if self.tables else boundary.region(ops, len(links))
            if flags is not None:
                take = f.selected + [e for (_, _, e), v in zip(links, flags) if e >= 0 and v]
                if f.graph.tour(take):
                    return take

    def piece(self, f, until):
        if not f.valid:
            return None
        if f.graph.tour(f.selected):
            return f.selected
        if 0 in f.used:
            # A wide graph can split into narrow pieces. Recompute the order
            # locally, including the forced return through each virtual vertex.
            take = self.linear(f.graph)
            if take and f.graph.tour(take):
                return take
            if take := self.tree(f):
                return take
            if f.high == 3 and f.graph.n >= 1000:
                from .switches import switches

                network = switches(f)
                if network and (result := network.solve(until)):
                    self.branch = "switches"
                    return result
        if f.high == 4 and 0 not in f.used:
            from .routes import rooms

            data = rooms(f)
            if data:
                net, inside = data
                if all(len(row) == 6 for row in net.blocks):
                    from .periods import discover

                    plan = discover(net, until, self.tables is not None)
                    if plan is not None:
                        from .courses import courses

                        path = courses(net, plan, until)
                        result = net.restore(f, inside, path)
                        self.periods.append(
                            dict(
                                regions=net.n,
                                p_length=plan.p_length,
                                b_return=plan.b_return,
                                restored=bool(result),
                            )
                        )
                        if result:
                            self.branch = "courses"
                            return result
                    if perf_counter() < until:
                        from .canonical import transit

                        if result := net.restore(f, inside, transit(net, until)):
                            self.branch = "transit"
                            return result
        if f.high == 4:
            # Use MiniSatGH for this bounded edge search. MiniSat22 crashed
            # in solve_limited here during a Windows full-set run. Keep time
            # for CaDiCaL when a component stalls under a new vertex order.
            now = perf_counter()
            if now >= until:
                return
            cutoff = now + min(5.0, (until - now) / 2)
            if path := search(f, cutoff, "mgh"):
                return path
        if perf_counter() < until:
            return search(f, until, "cadical195")

    def solve(self, g, seconds=90):
        self.periods = []
        self.branch = "split"
        until = perf_counter() + seconds
        f = Field(g)
        if not f.valid:
            return None
        if path := g.tour(f.selected):
            self.branch = "forced"
            return path
        if take := self.linear(g):
            if path := g.tour(take):
                self.branch = "linear"
                return path
        if len(g.edges) > 2 * g.n:
            trial = f.hub_trial()
            if trial and trial.valid:
                if path := g.tour(trial.selected) or g.tour(self.tree(trial, True) or []):
                    self.branch = "hub"
                    return path
        if 0 in f.used:
            if take := self.tree(f, True):
                self.branch = "region"
                return g.tour(take)
        # A two-edge cut forces both edges. Restore only real edge IDs,
        # then check the merged result on the original graph.
        if split := decompose(g):
            required, pieces = split
            for piece, origin in pieces:
                chosen = self.piece(Field(piece), until)
                if not chosen:
                    break
                required.extend(origin[e] for e in chosen if origin[e] >= 0)
            else:
                if path := g.tour(required):
                    return path
        self.branch = "sat"
        if perf_counter() < until:
            return g.tour(search(f, until) or [])
