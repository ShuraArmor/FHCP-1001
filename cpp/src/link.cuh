#ifdef __CUDACC_RTC__
#define LOCAL __device__ __forceinline__
typedef unsigned long long Key;
#else
#define LOCAL inline
#endif
LOCAL int digit(Key x, int u) {
    return (x >> (4 * u)) & 15;
}
LOCAL Key put(Key x, int u, int a) {
    return (x & ~(15ull << (4 * u))) | (Key(a) << (4 * u));
}
LOCAL Key edge(int a, int b) {
    return put(put(0, a, b + 1), b, a + 1);
}
LOCAL int firstbit(Key w) {
#ifdef __CUDACC_RTC__
    return __ffsll(w) - 1;
#else
    return __builtin_ctzll(w);
#endif
}
LOCAL int ones(Key w) {
#ifdef __CUDACC_RTC__
    return __popcll(w);
#else
    return __builtin_popcountll(w);
#endif
}
// Partial paths expose degree zero, a paired endpoint, or saturated (15).
// Pairs in B are abstract edges. A closed loop is legal only if all live
// vertices are saturated and every remaining vertex belongs to this table.
LOCAL Key combine(Key a, Key b, int forget, int left) {
    const Key lo = 0x1111111111111111ull;
    bool loop = false;
    if (forget >= 0) {
        int x = digit(a, forget), y = digit(b, forget);
        if ((x == 0) != (y == 15) || (x == 15) != (y == 0))
            return ~0ull;
    }
    Key pending = (b | (b >> 1) | (b >> 2) | (b >> 3)) & lo;
    while (pending) {
        int u = firstbit(pending) >> 2;
        pending &= pending - 1;
        int x = digit(a, u), v = digit(b, u);
        if (x == 15)
            return ~0ull;
        if (v == 15) {
            if (x)
                return ~0ull;
            a = put(a, u, 15);
            continue;
        }
        v--;
        pending &= ~(1ull << (4 * v));
        int y = digit(a, v);
        if (y == 15)
            return ~0ull;
        a = put(put(a, u, 15), v, 15);
        if (x == v + 1) {
            if (loop || left > 14)
                return ~0ull;
            loop = true;
        } else {
            int p = x ? x - 1 : u, q = y ? y - 1 : v;
            a = put(put(a, p, q + 1), q, p + 1);
        }
    }
    if (loop && ones(a & (a >> 1) & (a >> 2) & (a >> 3) & lo) != left)
        return ~0ull;
    return forget < 0 ? a : put(a, forget, 0);
}
