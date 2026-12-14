"""Numba CUDA kernels for path and region boundary tables."""

from . import boundary
import numpy as np
from numba import cuda, int32, int64

extend = cuda.jit(device=True)(boundary.extend.py_func)
combine = cuda.jit(device=True)(boundary.combine.py_func)


@cuda.jit(device=True)
def insert(table, width, k, counter):
    # A successful atomic claim owns the traceback for this signature.
    h = ((k ^ (k >> 27)) * 6364136223846793005 >> 32) & (width - 1)
    for z in range(width):
        old = cuda.atomic.cas(table, h, int64(-1), int64(k))
        if old == k:
            return -1
        if old == -1:
            return cuda.atomic.add(counter, 0, 1)
        h = (h + 1) & (width - 1)
        if z == 31 and counter[0] >= 3072:
            break
    return -1


@cuda.jit
def frontier(steps, trace, answer):
    lane = cuda.threadIdx.x
    rows = cuda.shared.array((2, 1024), int64)
    table = cuda.shared.array(2048, int64)
    total = cuda.shared.array(1, int32)
    if lane == 0:
        rows[0, 0] = 0
    count = 1
    cuda.syncthreads()
    for t in range(len(steps)):
        for j in range(lane, 2048, cuda.blockDim.x):
            table[j] = -1
        if lane == 0:
            total[0] = 0
        cuda.syncthreads()
        for r in range(lane, 2 * count, cuda.blockDim.x):
            k = extend(rows[t % 2, r // 2], r % 2, steps, t)
            if k >= 0:
                pos = insert(table, 2048, k, total)
                if 0 <= pos < 1024:
                    rows[1 - t % 2, pos] = k
                    trace[t, pos] = r
        cuda.syncthreads()
        count = min(1024, total[0])
        cuda.syncthreads()
        if not count:
            if lane == 0:
                answer[0] = -1
            return
    if lane == 0:
        pos = 0
        for t in range(len(steps) - 1, -1, -1):
            r = trace[t, pos]
            answer[t] = r % 2
            pos = r // 2


@cuda.jit
def wave(ops, ids, start, states, trace, offset, count, cursor):
    # One block per region. Kernel launches separate dependency levels.
    table = cuda.shared.array(4096, int64)
    total = cuda.shared.array(1, int32)
    t = ids[start + cuda.blockIdx.x]
    lane = cuda.threadIdx.x
    a, b, forget, left = ops[t, 0], ops[t, 1], ops[t, 2], ops[t, 3]
    if ops[t, 4] == 0:
        if lane == 0:
            offset[t] = 2 * t
            count[t] = 2 - left
            states[2 * t] = 0
            states[2 * t + 1 - left] = ((b + 1) << (4 * a)) | ((a + 1) << (4 * b))
        return
    ny = count[b] if b >= 0 else 1
    num = count[a] * ny
    width = 32
    while width < 4096 and width < 2 * num:
        width *= 2
    for j in range(lane, width, cuda.blockDim.x):
        table[j] = -1
    if lane == 0:
        total[0] = 0
        offset[t] = cuda.atomic.add(cursor, 0, int32(min(num, 3072)))
    cuda.syncthreads()
    base = offset[t]
    if base + min(num, 3072) > len(states):
        if lane == 0:
            count[t] = 0
        return
    for r in range(lane, num, cuda.blockDim.x):
        i, j = r // ny, r % ny
        y = states[offset[b] + j] if b >= 0 else 0
        k = combine(states[offset[a] + i], y, forget, left)
        if k >= 0:
            pos = insert(table, width, k, total)
            if 0 <= pos < 3072:
                states[base + pos] = k
                trace[base + pos] = (i << 16) | j
    cuda.syncthreads()
    if lane == 0:
        count[t] = min(total[0], 3072)


@cuda.jit
def decode(ops, leaves, states, trace, offset, count, choice):
    n = len(ops)
    if count[n - 1] == 0 or states[offset[n - 1]] != 0:
        choice[0] = -1
        return
    choice[n - 1] = 0
    for t in range(n - 1, leaves - 1, -1):
        r = trace[offset[t] + choice[t]]
        choice[ops[t, 0]] = r >> 16
        if ops[t, 1] >= 0:
            choice[ops[t, 1]] = r & 65535
    for t in range(leaves):
        choice[t] = states[offset[t] + choice[t]] != 0


def linear(steps):
    trace = cuda.device_array((len(steps), 1024), np.int16)
    result = cuda.device_array(len(steps), np.int32)
    frontier[1, 128](cuda.to_device(steps), trace, result)
    flags = result.copy_to_host()
    return flags if flags[0] >= 0 else None


class Tables:
    def __init__(self):
        self.states = cuda.device_array(12000000, np.int64)
        self.trace = cuda.device_array(12000000, np.int32)

    def region(self, plan):
        links, ops, ids, levels = plan
        leaves = len(links)
        if 2 * leaves > self.states.size:
            return None
        off, cnt, result = [cuda.device_array(len(ops), np.int32) for _ in range(3)]
        cursor = cuda.to_device(np.array([2 * leaves], np.int32))
        ops, ids = cuda.to_device(ops), cuda.to_device(ids)
        start = 0
        for blocks in levels:
            if blocks:
                wave[int(blocks), 128](ops, ids, start, self.states, self.trace, off, cnt, cursor)
                start += int(blocks)
        decode[1, 1](ops, leaves, self.states, self.trace, off, cnt, result)
        flags = result[:leaves].copy_to_host()
        return flags if flags[0] >= 0 else None
