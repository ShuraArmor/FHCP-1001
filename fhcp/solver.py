"""Structural dispatch, reconstruction and verification on the input graph."""

from time import perf_counter
from . import boundary
from .plans import sequence, region_plan
from .graph import Field, decompose
from .search import search


class Solver:
    """Reuse the GPU buffers across graphs. A failed branch means unknown."""

    def __init__(self, device="auto"):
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
                    if net.n % 10 == 0:
                        from .courses import courses

                        path = courses(net, until, self.tables is not None)
                        self.branch = "courses"
                    else:
                        from .canonical import transit

                        path = transit(net, until)
                        self.branch = "transit"
                    if result := net.restore(f, inside, path):
                        return result
        return search(f, until, "m22" if f.high == 4 else "cadical195")

    def solve(self, g, seconds=90):
        self.branch = "split"
        until = perf_counter() + seconds
        f = Field(g)
        if not f.valid:
            return None
        if path := g.tour(f.selected):
            self.branch = "forced"
            return path
        if seq := sequence(g):
            steps, ids = seq
            if self.tables:
                from .gpu import linear

                flags = linear(steps)
            else:
                flags = boundary.linear(steps)
            if flags is not None:
                if path := g.tour([e for e, v in zip(ids, flags) if v]):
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
