"""Match forward and reverse half walks and propagate 1024 orientations."""

from numba import cuda, int32, uint32
import numpy as np


@cuda.jit
def halves(arcs, count, out):
    ends = cuda.shared.array(128, int32)
    codes = cuda.shared.array(128, int32)
    block = cuda.blockIdx.x
    d = block // len(arcs)
    start = block % len(arcs)
    h = 7 if d else 5
    width = 1 << h
    lane = cuda.threadIdx.x
    reverse = lane >= width
    bits = lane & (width - 1)
    v = start
    z = 0
    if lane < 2 * width:
        for t in range(h):
            j = (bits >> (h - 1 - t)) & 1
            if reverse:
                x = arcs[v, 2 + j]
                z |= ((x & 1) ^ d) << t
                x >>= 1
            else:
                x = arcs[v, j ^ d]
            if x <= start:
                if (
                    not reverse
                    and x == start
                    and (2 * h) % (t + 1) == 0
                    and bits % (1 << (h - 1 - t)) == 0
                ):
                    pos = cuda.atomic.add(count, 0, 1)
                    if pos < len(out):
                        out[pos] = (block << 14) | (bits << h)
                v = -1
                break
            v = x
        if reverse:
            ends[bits] = v
            codes[bits] = z
    cuda.syncthreads()
    if not reverse and v >= 0:
        for j in range(width):
            if ends[j] == v:
                pos = cuda.atomic.add(count, 0, 1)
                if pos < len(out):
                    out[pos] = (block << 14) | (bits << h) | codes[j]


@cuda.jit
def support(code, tails, result):
    dom = cuda.shared.array(1200, uint32)
    sup = cuda.shared.array(7200, uint32)
    status = cuda.shared.array(2, uint32)
    w = cuda.blockIdx.x
    lane = cuda.threadIdx.x
    n = len(tails)
    full = uint32(0xFFFFFFFF)
    for i in range(lane, 2 * n, cuda.blockDim.x):
        dom[i] = result[w, i]
    cuda.syncthreads()
    # Every bit is an independent initial orientation. Retain a direction
    # only when both periods support it at all three tails of the triple.
    for iteration in range(32):
        for j in range(lane, 12 * n, cuda.blockDim.x):
            sup[j] = 0
        if lane == 0:
            status[0], status[1] = full, 0
        cuda.syncthreads()
        for c in range(lane, code.shape[1], cuda.blockDim.x):
            mask = full
            for i in range(14):
                k = code[i, c]
                if k < 0:
                    break
                mask &= dom[k >> 13]
            if mask:
                for i in range(14):
                    k = code[i, c]
                    if k < 0:
                        break
                    cuda.atomic.or_(sup, k & 8191, uint32(mask))
        cuda.syncthreads()
        for g in range(lane, n, cuda.blockDim.x):
            x, y = dom[2 * g], dom[2 * g + 1]
            for j in range(3):
                a = 4 * tails[g, j]
                x &= sup[a] & sup[a + 2]
                y &= sup[a + 1] & sup[a + 3]
            diff = (dom[2 * g] ^ x) | (dom[2 * g + 1] ^ y)
            cuda.atomic.or_(status, 1, uint32(diff))
            cuda.atomic.and_(status, 0, uint32(x | y))
            dom[2 * g], dom[2 * g + 1] = x, y
        cuda.syncthreads()
        stop = (status[0] & status[1]) == 0
        cuda.syncthreads()
        if stop:
            break
    for i in range(lane, 2 * n, cuda.blockDim.x):
        result[w, i] = dom[i] & status[0]


def candidates(arcs):
    out = cuda.device_array(1000000, np.int32)
    size = cuda.to_device(np.zeros(1, np.int32))
    halves[2 * len(arcs), 256](cuda.to_device(arcs), size, out)
    n = int(size.copy_to_host()[0])
    return out[: min(n, len(out))].copy_to_host()


def choose(code, tails):
    n = len(tails)
    result = np.full((32, 2 * n), 0xFFFFFFFF, np.uint32)
    for i in range(min(10, n)):
        for w in range(32):
            a = sum(((32 * w + j) >> i & 1) << j for j in range(32))
            result[w, 2 * i : 2 * i + 2] = (0xFFFFFFFF ^ a, a)
    device = cuda.to_device(result)
    support[32, 256](cuda.to_device(code), cuda.to_device(tails), device)
    domains = device.copy_to_host()
    alive = np.bitwise_and.reduce(domains[:, 0::2] ^ domains[:, 1::2], axis=1)
    for w in np.flatnonzero(alive):
        bit = int(alive[w]) & -int(alive[w])
        return [int(bool(int(x) & bit)) for x in domains[w, 1::2]]
