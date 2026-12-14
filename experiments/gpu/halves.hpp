#include <omp.h>
#pragma once
#include "device.hpp"
#include "chain.hpp"
struct PathsGpu{
 CUmodule mod;CUfunction kernel,propagate; Buffer cells,ports,domains;
 Buffer input,count,out;
 int limit=500000;
 PathsGpu(){
    string s=filetext("halves.cu");
    nvrtcProgram pg;ck(nvrtcCreateProgram(&pg,s.c_str(),"halves.cu",0,nullptr,nullptr));
    const char* opts[]={"--gpu-architecture=compute_61","--std=c++14"};
    auto err=nvrtcCompileProgram(pg,2,opts);
    if(err){size_t n;ck(nvrtcGetProgramLogSize(pg,&n));string log(n,0);ck(nvrtcGetProgramLog(pg,log.data()));cerr<<log;ck(err);}
    size_t n;ck(nvrtcGetPTXSize(pg,&n));vector<char> ptx(n);
    ck(nvrtcGetPTX(pg,ptx.data()));ck(nvrtcDestroyProgram(&pg));ck(cuModuleLoadData(&mod,ptx.data()));
    ck(cuModuleGetFunction(&kernel,mod,"halves"));
    ck(cuModuleGetFunction(&propagate,mod,"support")); cells.alloc(14*50000*4);ports.alloc(1800*4);domains.alloc(32*1200*4);input.alloc(4*4*1800);count.alloc(4);out.alloc(limit*4);
 }
 V enumerate(const V&a,int m){
    if(m>1800)throw runtime_error("size");
    input.put(a);V z(1);count.put(z);
    void* args[]={&input.p,&m,&count.p,&out.p,&limit};
    ck(cuLaunchKernel(kernel,2*m,1,1,256,1,1,0,0,args,nullptr));
    count.get(z);
    if(z[0]>limit)throw runtime_error("capacity");
    V keys(z[0]);if(z[0])out.get(keys);
    sort(keys.begin(),keys.end());
    return keys;
 }
};
PathsGpu *accelerator=nullptr;
V layout(const Routes&r,const V&sign){
 int m=sign.size();V a(4*m);
 for(int v=0;v<m;v++)for(int j=0;j<2;j++){
     a[4*v+j]=r.adj[0][v][j^sign[v]];
     int t=r.adj[1][v][j];
     if(r.adj[0][t][0]==r.adj[0][t][1])throw runtime_error("duplicate link");
     a[4*v+2+j]=2*t+((r.adj[0][t][0]!=v)^sign[t]);
 }
 return a;
}
// CPU baseline builds a linked table of suffixes, and visits each prefix once.
V cpu_halves(const V&a,int m,int workers){
 vector<V> parts(workers);
 #pragma omp parallel num_threads(workers)
 {
  V head(m,-1);int next[128],suffix[128],dest[128];
  V& keys=parts[omp_get_thread_num()];
  #pragma omp for schedule(static)
  for(int id=0;id<2*m;id++){
   int d=id>=m,s=id-d*m,h=d?7:5,sz=0;
   auto reverse_walk=[&](auto&& self,int v,int t,int code)->void{
     if(t==h){
       next[sz]=head[v];dest[sz]=v;suffix[sz]=code;head[v]=sz++;
       return;
     }
     for(int j=0;j<2;j++){
       int x=a[4*v+2+j];if((x>>1)>s)self(self,x>>1,t+1,code|(((x&1)^d)<<t));
     }
   };
   reverse_walk(reverse_walk,s,0,0);
   auto forward_walk=[&](auto&& self,int v,int t,int code)->void{
     if(t==h){
       for(int k=head[v];k>=0;k=next[k])keys.push_back((id<<14)|code|suffix[k]);
       return;
     }
     for(int j=0;j<2;j++){
       int x=a[4*v+(j^d)],w=code|(j<<(2*h-1-t));
       if(x>s)self(self,x,t+1,w);
       if(x==s&&(2*h)%(t+1)==0)keys.push_back((id<<14)|w);
     }
   };
   forward_walk(forward_walk,s,0,0);
   for(int i=0;i<sz;i++)head[dest[i]]=-1;
  }
 }
 V keys;for(auto& p:parts)keys.insert(keys.end(),p.begin(),p.end());
 sort(keys.begin(),keys.end());
 return keys;
}

