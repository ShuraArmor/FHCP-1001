"""Enumerate orbits by meeting half walks and propagate packed orientations."""

from numba import cuda, int32, uint32
import numpy as np

from .periods import MAX_PERIOD, MAX_REGIONS, MAX_WALKS, SUPPORT_BITS, SUPPORT_MASK

HALF_WIDTH = 1 << (MAX_PERIOD // 2)
WORDS = 32
DOMAIN_SIZE = 4 * MAX_REGIONS
SUPPORT_SIZE = 24 * MAX_REGIONS


@cuda.jit
def halves(arcs, length, count, out):
    # One block per minimum state. A lane can do one walk in each direction.
    # The forward side gets the extra step for odd lengths.
    ends = cuda.shared.array(HALF_WIDTH, int32)
    codes = cuda.shared.array(HALF_WIDTH, int32)
    start = cuda.blockIdx.x
    lane = cuda.threadIdx.x
    back = length // 2
    front = length - back
    if lane < 1 << back:
        v = start
        z = 0
        for t in range(back):
            x = arcs[v, 2 + ((lane >> t) & 1)]
            z |= (x & 1) << t
            v = x >> 1
            if v <= start:
                v = -1
                break
        ends[lane] = v
        codes[lane] = z
    cuda.syncthreads()
    if lane < 1 << front:
        v = start
        for t in range(front):
            v = arcs[v, (lane >> (front - 1 - t)) & 1]
            if v <= start and length > 1:
                return
        for j in range(1 << back):
            if ends[j] == v:
                pos = cuda.atomic.add(count, 0, 1)
                if pos < len(out):
                    out[pos] = (start << length) | (lane << back) | codes[j]


@cuda.jit
def support(code, tails, result):
    dom = cuda.shared.array(DOMAIN_SIZE, uint32)
    sup = cuda.shared.array(SUPPORT_SIZE, uint32)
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
            for i in range(code.shape[0]):
                k = code[i, c]
                if k < 0:
                    break
                mask &= dom[k >> SUPPORT_BITS]
            if mask:
                for i in range(code.shape[0]):
                    k = code[i, c]
                    if k < 0:
                        break
                    cuda.atomic.or_(sup, k & SUPPORT_MASK, uint32(mask))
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


def candidates(arcs, length):
    out = cuda.device_array(MAX_WALKS, np.int32)
    size = cuda.to_device(np.zeros(1, np.int32))
    halves[len(arcs), HALF_WIDTH](cuda.to_device(arcs), length, size, out)
    n = int(size.copy_to_host()[0])
    if n > len(out):
        return None
    return out[:n].copy_to_host() if n else np.empty(0, np.int32)


def choose(code, tails):
    n = len(tails)
    result = np.full((WORDS, 2 * n), 0xFFFFFFFF, np.uint32)
    # Each word holds 32 trials. Pin only the bits needed to seed these trials.
    seed_bits = (WORDS * 32 - 1).bit_length()
    for i in range(min(seed_bits, n)):
        for w in range(WORDS):
            a = sum(((32 * w + j) >> i & 1) << j for j in range(32))
            result[w, 2 * i : 2 * i + 2] = (0xFFFFFFFF ^ a, a)
    device = cuda.to_device(result)
    support[WORDS, 256](cuda.to_device(code), cuda.to_device(tails), device)
    domains = device.copy_to_host()
    alive = np.bitwise_and.reduce(domains[:, 0::2] ^ domains[:, 1::2], axis=1)
    for w in np.flatnonzero(alive):
        bit = int(alive[w]) & -int(alive[w])
        return [int(bool(int(x) & bit)) for x in domains[w, 1::2]]
