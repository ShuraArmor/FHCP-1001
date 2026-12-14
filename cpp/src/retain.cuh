// One block per graph. Two rows of frontier labels. Each lane extends
// independent paths. Equal external signatures coalesce via atomicCAS.
typedef unsigned long long Key;
__device__ int code(Key x, int i) {
    return int(x >> (4 * i)) & 15;
}
__device__ Key setcode(Key x, int i, int y) {
    return (x & ~(15ull << (4 * i))) | (Key(y) << (4 * i));
}
__device__ int deg(int x) {
    return x == 0 ? 0 : (x == 15 ? 2 : 1);
}
extern "C" __global__ void frontier(int m, const int *steps, unsigned short *trace, int *answer) {
    __shared__ Key rows[2][1024], table[2048];
    __shared__ int count, total, peak;
    int lane = threadIdx.x;
    if (!lane) {
        count = 1;
        peak = 1;
        rows[0][0] = 0;
    }
    __syncthreads();
    for (int j = 0; j < m; j++) {
        for (int i = lane; i < 2048; i += blockDim.x)
            table[i] = ~0ull;
        if (!lane)
            total = 0;
        __syncthreads();
        const int *p = steps + j * 5;
        int a = p[0], b = p[1], la = p[2], lb = p[3], mask = p[4];
        for (int r = lane; r < 2 * count; r += blockDim.x) {
            Key k = rows[j & 1][r / 2];
            int x = code(k, a), y = code(k, b), d = deg(x), e = deg(y);
            if (!(r & 1)) {
                if (d + la < 2 || e + lb < 2)
                    continue;
            } else {
                if (d == 2 || e == 2 || d + la < 1 || e + lb < 1)
                    continue;
                if (x == b + 1) {
                    if (mask < 0)
                        continue;
                    bool ok = true;
                    for (int i = 0; i < 14; i++)
                        if (i != a && i != b && (mask >> i & 1) && code(k, i) != 15)
                            ok = false;
                    if (!ok)
                        continue;
                    k = setcode(setcode(k, a, 15), b, 15);
                } else {
                    int u = x ? x - 1 : a, v = y ? y - 1 : b;
                    k = setcode(setcode(k, a, 15), b, 15);
                    k = setcode(setcode(k, u, v + 1), v, u + 1);
                }
            }
            if (!la)
                k = setcode(k, a, 0);
            if (!lb)
                k = setcode(k, b, 0);
            int h = int(((k ^ (k >> 27)) * 11400714819323198485ull) >> 53);
            for (int probe = 0; probe < 2048; probe++, h = (h + 1) & 2047) {
                Key old = atomicCAS(table + h, ~0ull, k);
                if (old == k)
                    break;
                if (old == ~0ull) {
                    int pos = atomicAdd(&total, 1);
                    if (pos < 1024) {
                        rows[1 - (j & 1)][pos] = k;
                        trace[1024 * j + pos] = r;
                    }
                    break;
                }
            }
        }
        __syncthreads();
        if (total == 0) {
            if (!lane) {
                answer[0] = peak > 1024 ? -1 : 0;
                answer[1] = total;
            }
            return;
        }
        if (!lane) {
            count = total > 1024 ? 1024 : total;
            if (total > peak)
                peak = total;
        }
        __syncthreads();
    }
    if (!lane) {
        int pos = 0;
        answer[0] = rows[m & 1][0] == 0 ? 1 : -2;
        answer[1] = peak;
        for (int j = m - 1; j >= 0; j--) {
            int r = trace[1024 * j + pos];
            answer[j + 2] = r & 1;
            pos = r / 2;
        }
    }
}
