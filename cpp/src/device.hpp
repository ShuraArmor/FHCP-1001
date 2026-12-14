#pragma once
#include <cuda.h>
#include <nvrtc.h>
#include "eval.hpp"
void ck(CUresult r) {
    if (r) {
        const char *s;
        cuGetErrorString(r, &s);
        throw runtime_error(s);
    }
}
void ck(nvrtcResult r) {
    if (r)
        throw runtime_error(nvrtcGetErrorString(r));
}
struct Buffer {
    CUdeviceptr p = 0;
    void alloc(size_t bytes) {
        ck(cuMemAlloc(&p, bytes));
    }
    void put(const V &v) {
        ck(cuMemcpyHtoD(p, v.data(), v.size() * 4));
    }
    void get(V &v) {
        ck(cuMemcpyDtoH(v.data(), p, v.size() * 4));
    }
    ~Buffer() {
        if (p)
            cuMemFree(p);
    }
};
string filetext(string name) {
    ifstream f(name);
    if (!f)
        throw runtime_error("missing " + name);
    return string((istreambuf_iterator<char>(f)), {}) + "\n";
}
struct Device {
    CUdevice dev;
    CUcontext ctx;
    CUmodule mod;
    CUfunction wave, decode, front;
    Buffer steps, trace, answer, ops, ids, states, prev, off, cnt, meta, selected;
    int cap = 50000, limit = 20000000, nops = 110000;
    int peak = 0, used = 0, trim = 0;
    Device() {
        ck(cuInit(0));
        ck(cuDeviceGet(&dev, 0));
        ck(cuCtxCreate(&ctx, CU_CTX_SCHED_BLOCKING_SYNC, dev));
        auto src = filetext("link.cuh") + filetext("region.cuh");
        string legacy = filetext("retain.cuh");

        src += legacy.substr(legacy.find("__device__ int code"));
        nvrtcProgram pg;
        ck(nvrtcCreateProgram(&pg, src.c_str(), "atlas.cu", 0, nullptr, nullptr));
        const char *opts[] = {"--gpu-architecture=compute_61", "--std=c++14"};
        auto err = nvrtcCompileProgram(pg, 2, opts);
        if (err) {
            size_t n;
            ck(nvrtcGetProgramLogSize(pg, &n));
            vector<char> log(n);
            ck(nvrtcGetProgramLog(pg, log.data()));
            cerr << log.data();
            ck(err);
        }
        size_t n;
        ck(nvrtcGetPTXSize(pg, &n));
        vector<char> ptx(n);
        ck(nvrtcGetPTX(pg, ptx.data()));
        ck(nvrtcDestroyProgram(&pg));
        ck(cuModuleLoadData(&mod, ptx.data()));
        ck(cuModuleGetFunction(&wave, mod, "wave"));
        ck(cuModuleGetFunction(&decode, mod, "decode"));
        ck(cuModuleGetFunction(&front, mod, "frontier"));
        steps.alloc(5 * cap * 4);
        trace.alloc(2048 * cap);
        answer.alloc((cap + 2) * 4);
        ops.alloc(nops * sizeof(Op));
        ids.alloc(nops * 4);
        states.alloc(limit * 8);
        prev.alloc(limit * 4);
        off.alloc(nops * 4);
        cnt.alloc(nops * 4);
        meta.alloc(16);
        selected.alloc(nops * 4);
    }
    V region(const Field &f, const Reduced &r, const Plan &p) {
        int n = p.ops.size(), leaves = r.links.size();
        if (n > nops)
            return {};
        V pos(p.depth + 2), schedule(n);
        for (auto o : p.ops)
            pos[o.level + 1]++;
        partial_sum(pos.begin(), pos.end(), pos.begin());
        V next = pos;
        for (int i = 0; i < n; i++)
            schedule[next[p.ops[i].level]++] = i;
        ck(cuMemcpyHtoD(ops.p, p.ops.data(), n * sizeof(Op)));
        ids.put(schedule);
        V stats = {leaves * 2, 0, 0, 0};
        meta.put(stats);
        for (int j = 0; j <= p.depth; j++) {
            int start = pos[j], groups = pos[j + 1] - start;
            void *args[] = {&ops.p, &ids.p, &start,  &states.p, &prev.p,
                            &off.p, &cnt.p, &meta.p, &limit};
            ck(cuLaunchKernel(wave, groups, 1, 1, j == 0 ? 32 : 128, 1, 1, 0, 0, args, nullptr));
        }
        void *args[] = {&ops.p, &n,     &leaves,     &states.p, &prev.p,
                        &off.p, &cnt.p, &selected.p, &meta.p};
        ck(cuLaunchKernel(decode, 1, 1, 1, 1, 1, 1, 0, 0, args, nullptr));
        meta.get(stats);
        used = stats[0];
        peak = stats[1];
        trim = stats[2];
        if (!stats[3])
            return {};
        V take(leaves);
        selected.get(take);
        Field ans(f);
        for (int i = 0; i < leaves; i++)
            if (take[i] && r.links[i].edge >= 0)
                ans.val[r.links[i].edge] = 1;
        return ans.tour();
    }
    V linear(const G &g, const V &events, const V &order) {
        int m = g.m;
        if (m > cap)
            return {};
        steps.put(events);
        void *args[] = {&m, &steps.p, &trace.p, &answer.p};
        ck(cuLaunchKernel(front, 1, 1, 1, 256, 1, 1, 0, 0, args, nullptr));
        V a(m + 2);
        answer.get(a);
        peak = a[1];
        trim = peak > 1024;
        if (a[0] != 1)
            return {};
        Field ans(g);
        for (int j = 0; j < m; j++)
            ans.val[order[j]] = a[j + 2];
        return ans.tour();
    }
};
