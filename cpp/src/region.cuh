struct Op {
    int a, b, forget, left, level, size;
};
extern "C" __global__ void wave(const Op *ops, const int *ids, int start, Key *states, int *prev,
                                int *off, int *cnt, int *meta, int limit) {
    // One CUDA block handles a region. Updates at one height read only prior levels.
    __shared__ Key bucket[4096];
    __shared__ int base, total;
    int id = ids[start + blockIdx.x], lane = threadIdx.x;
    Op o = ops[id];
    if (o.level == 0) {
        if (!lane) {
            int z = 2 * id;
            off[id] = z;
            cnt[id] = 2 - o.left;
            states[z] = 0;
            states[z + 1 - o.left] = edge(o.a, o.b);
        }
        return;
    }
    int nx = cnt[o.a], ny = o.b < 0 ? 1 : cnt[o.b], num = nx * ny;
    if (!num) {
        if (!lane)
            cnt[id] = 0;
        return;
    }
    int width = 32;
    while (width < 4096 && width < num * 2)
        width *= 2;
    for (int j = lane; j < width; j += blockDim.x)
        bucket[j] = ~0ull;
    if (!lane) {
        total = 0;
        base = atomicAdd(meta, min(num, 3072));
        off[id] = base;
    }
    __syncthreads();
    if (base + min(num, 3072) > limit) {
        if (!lane) {
            cnt[id] = 0;
            atomicExch(meta + 2, 1);
        }
        return;
    }
    int x0 = off[o.a], y0 = o.b < 0 ? 0 : off[o.b];
    for (int ij = lane; ij < num; ij += blockDim.x) {
        int i = ij / ny, j = ij - i * ny;
        Key k = combine(states[x0 + i], o.b < 0 ? 0 : states[y0 + j], o.forget, o.left);
        if (k == ~0ull)
            continue;
        int h = int(((k ^ (k >> 27)) * 11400714819323198485ull) >> 52) & (width - 1);
        for (int z = 0; z < width; z++, h = (h + 1) & (width - 1)) {
            Key old = atomicCAS(bucket + h, ~0ull, k);
            if (old == k)
                break;
            if (old == ~0ull) {
                int index = atomicAdd(&total, 1);
                if (index < 3072) {
                    states[base + index] = k;
                    prev[base + index] = (i << 16) | j;
                }
                break;
            }
            if (z == 31 && atomicAdd(&total, 0) >= 3072)
                break;
        }
    }
    __syncthreads();
    if (!lane) {
        atomicMax(meta + 1, total);
        if (total > 3072)
            atomicExch(meta + 2, 1);
        cnt[id] = min(total, 3072);
    }
}
extern "C" __global__ void decode(const Op *ops, int n, int leaves, const Key *states,
                                  const int *prev, const int *off, const int *cnt, int *selected,
                                  int *meta) {
    if (!cnt[n - 1] || states[off[n - 1]] != 0)
        return;
    meta[3] = 1;
    selected[n - 1] = 0;
    for (int i = n - 1; i >= leaves; i--) {
        Op o = ops[i];
        int r = prev[off[i] + selected[i]];
        selected[o.a] = r >> 16;
        if (o.b >= 0)
            selected[o.b] = r & 65535;
    }
    for (int i = 0; i < leaves; i++)
        selected[i] = states[off[i] + selected[i]] != 0;
}
