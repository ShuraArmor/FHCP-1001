"""Four bits per active vertex: unseen, path partner + 1, or saturated."""

from importlib.util import find_spec
import os
import shutil
from pathlib import Path

if os.name == "nt":
    # Use the NVIDIA binding on Windows when installed. CPU installs can omit it.
    if find_spec("cuda") is not None:
        os.environ.setdefault("NUMBA_CUDA_USE_NVIDIA_BINDING", "1")
    if nvcc := shutil.which("nvcc"):
        os.environ.setdefault("CUDA_HOME", str(Path(nvcc).parent.parent))
        os.environ.setdefault("CUDA_PATH", os.environ["CUDA_HOME"])

import numpy as np
from numba import njit


@njit
def combine(a, b, forget, left):
    """Join two disjoint sets of edges with a common boundary."""
    loop = False
    if forget >= 0:
        x, y = (a >> (4 * forget)) & 15, (b >> (4 * forget)) & 15
        if (x == 0) != (y == 15) or (x == 15) != (y == 0):
            return -1
    for u in range(14):
        v = (b >> (4 * u)) & 15
        if v <= u:
            continue
        x = (a >> (4 * u)) & 15
        if x == 15:
            return -1
        a |= 15 << (4 * u)
        if v == 15:
            if x:
                return -1
            continue
        v -= 1
        y = (a >> (4 * v)) & 15
        if y == 15:
            return -1
        a |= 15 << (4 * v)
        if x == v + 1:
            if loop or left > 14:
                return -1
            loop = True
        else:
            p = x - 1 if x else u
            q = y - 1 if y else v
            a = (a & ~(15 << (4 * p))) | ((q + 1) << (4 * p))
            a = (a & ~(15 << (4 * q))) | ((p + 1) << (4 * q))
    if loop:
        for i in range(14):
            if (a >> (4 * i)) & 15 == 15:
                left -= 1
        if left:
            return -1
    if forget >= 0:
        a &= ~(15 << (4 * forget))
    return a


@njit
def extend(key, take, steps, t):
    a, b, la, lb, mask = steps[t, 0], steps[t, 1], steps[t, 2], steps[t, 3], steps[t, 4]
    x, y = (key >> (4 * a)) & 15, (key >> (4 * b)) & 15
    dx, dy = int(x > 0) + int(x == 15), int(y > 0) + int(y == 15)
    if dx + la + take < 2 or dy + lb + take < 2:
        return -1
    if take:
        if dx == 2 or dy == 2:
            return -1
        key |= (15 << (4 * a)) | (15 << (4 * b))
        if x == b + 1:
            if mask < 0:
                return -1
            for i in range(14):
                if mask & (1 << i) and ((key >> (4 * i)) & 15) != 15:
                    return -1
        else:
            p, q = x - 1 if x else a, y - 1 if y else b
            key = (key & ~(15 << (4 * p))) | ((q + 1) << (4 * p))
            key = (key & ~(15 << (4 * q))) | ((p + 1) << (4 * q))
    if la == 0:
        key &= ~(15 << (4 * a))
    if lb == 0:
        key &= ~(15 << (4 * b))
    return key


@njit
def linear(steps):
    trace = np.empty((len(steps), 1024), np.int16)
    rows = np.empty((2, 1024), np.int64)
    rows[0, 0] = 0
    count = 1
    for t in range(len(steps)):
        seen = set()
        for r in range(count * 2):
            k = extend(rows[t % 2, r // 2], r % 2, steps, t)
            if k >= 0 and k not in seen:
                rows[1 - t % 2, len(seen)] = k
                trace[t, len(seen)] = r
                seen.add(k)
                if len(seen) == 1024:
                    break
        count = len(seen)
        if not count:
            return None
    result = np.empty(len(steps), np.int32)
    pos = 0
    for t in range(len(steps) - 1, -1, -1):
        r = trace[t, pos]
        result[t] = r % 2
        pos = r // 2
    return result


@njit
def region(ops, leaves):
    states = []
    trace = []
    size = 0
    for t in range(len(ops)):
        a, b, forget, left = ops[t, 0], ops[t, 1], ops[t, 2], ops[t, 3]
        if t < leaves:
            key = ((b + 1) << (4 * a)) | ((a + 1) << (4 * b))
            row = np.zeros(2 - left, np.int64)
            row[-1] = key
            states.append(row)
            trace.append(np.empty(0, np.int32))
            continue
        x = states[a]
        y = states[b] if b >= 0 else np.zeros(1, np.int64)
        cap = min(len(x) * len(y), 3072)
        row = np.empty(cap, np.int64)
        prev = np.empty(cap, np.int32)
        seen = set()
        for r in range(len(x) * len(y)):
            i, j = divmod(r, len(y))
            k = combine(x[i], y[j], forget, left)
            if k >= 0 and k not in seen:
                row[len(seen)] = k
                prev[len(seen)] = (i << 16) | j
                seen.add(k)
                if len(seen) == cap:
                    break
        size += cap
        if not seen or size > 12000000:
            return None
        states.append(row[: len(seen)])
        trace.append(prev)
    choice = np.zeros(len(ops), np.int32)
    for t in range(len(ops) - 1, leaves - 1, -1):
        r = trace[t][choice[t]]
        choice[ops[t, 0]] = r >> 16
        if ops[t, 1] >= 0:
            choice[ops[t, 1]] = r & 65535
    for i in range(leaves):
        choice[i] = states[i][choice[i]] != 0
    return choice[:leaves]
