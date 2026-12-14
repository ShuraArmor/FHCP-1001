#pragma once
// Packed candidate incidence records: high bits specify the direction
// literal. Low bits address one tail, exponent and orientation.
struct Support {
 V code,tails;
 int n,sz;
 static constexpr int words=32;
 Support(const Routes& r,const V& group,const V& sign,const V& keys):n(group.size()/3),sz(0){
    int m=group.size();
    V used(m),state(n,-1),freq(n);
    tails.resize(m);
    for(int i=0;i<m;i++){int g=group[i];tails[g*3+freq[g]++]=i;}
    vector<array<int,14>> cycles;cycles.reserve(keys.size());
    for(int item:keys){
        int s=item>>14,d=s/m,x=s%m,k=d?14:10,len=0;
        int v[14];array<int,14> q;q.fill(-1);
        for(int i=k-1;i>=0;i--){
          int j=(item>>i)&1,g=group[x];
          if(used[x]||(state[g]>=0&&state[g]!=j))break;
          used[x]=1;state[g]=j;v[len]=x;
          q[len++]=((2*g+j)<<13)|(4*x+2*d+j);
          x=r.adj[0][x][j^d^sign[x]];
          if(x==s%m){if(k%len==0)cycles.push_back(q);break;}
        }
        for(int a=0;a<len;a++){used[v[a]]=0;state[group[v[a]]]=-1;}
    }
    sz=cycles.size();code.resize(14*sz);
    for(int i=0;i<sz;i++)for(int j=0;j<14;j++)code[i+j*sz]=cycles[i][j];
 }
 V cpu(int workers)const{
    V out(words*2*n);
    #pragma omp parallel for num_threads(workers) schedule(dynamic,1)
    for(int w=0;w<words;w++){
      vector<unsigned> dom(n*2,~0u),sup(n*12);
      for(int g=0;g<10;g++){
         unsigned a=0;for(int bit=0;bit<32;bit++)if(((32*w+bit)>>g)&1)a|=1u<<bit;
         dom[2*g+1]=a;dom[2*g]=~a;
      }
      unsigned alive=~0u;
      for(int round=0;round<32;round++){
        fill(sup.begin(),sup.end(),0u);
        for(int c=0;c<sz;c++){
           unsigned ok=~0u;
           for(int i=c;i<14*sz&&code[i]>=0&&ok;i+=sz)ok&=dom[code[i]>>13];
           if(ok)for(int i=c;i<14*sz&&code[i]>=0;i+=sz)sup[code[i]&8191]|=ok;
        }
        unsigned diff=0;
        for(int g=0;g<n;g++){
           unsigned x=dom[2*g],y=dom[2*g+1];
           for(int j=0;j<3;j++){
             int a=4*tails[g*3+j];x&=sup[a]&sup[a+2];y&=sup[a+1]&sup[a+3];
           }
           diff|=(dom[2*g]^x)|(dom[2*g+1]^y);dom[2*g]=x;dom[2*g+1]=y;
           alive&=x|y;
        }
        if(!alive||!(diff&alive))break;
      }
      for(int j=0;j<2*n;j++)out[2*n*w+j]=dom[j]&alive;
    }
    return out;
 }
 V gpu(PathsGpu& dev)const{
    V result(words*2*n);
    int k=sz,v=n;
    dev.cells.put(code);dev.ports.put(tails);
    void* args[]={&dev.cells.p,&k,&dev.ports.p,&v,&dev.domains.p};
    ck(cuLaunchKernel(dev.propagate,words,1,1,256,1,1,0,0,args,nullptr));
    dev.domains.get(result);return result;
 }
 V choose(const V&out)const{
    for(int w=0;w<words;w++){
      unsigned alive=~0u;
      for(int j=0;j<n;j++)alive&=out[2*n*w+2*j]^out[2*n*w+2*j+1];
      if(!alive)continue;
      unsigned mask=alive&-alive;V a(n);
      for(int j=0;j<n;j++)a[j]=(out[2*n*w+2*j+1]&mask)!=0;
      return a;
    }
    return {};
 }
};
