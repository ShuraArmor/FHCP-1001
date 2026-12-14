/* 1 block per root and exponent. Slots [0,H) walk out, [H,2H) walk in.
   The high bits identify the exponent and the least vertex. The low
   14 bits encode the branch choices, most significant decision first. */
extern "C" __global__ void halves(const int* __restrict__ a,int m,int* count,int* out,int limit){
 const int id=blockIdx.x,d=id>=m,s=id-d*m,h=d?7:5,H=1<<h;
 int lane=threadIdx.x;
 bool active=lane<2*H;
 __shared__ int end[128],code[128];
 bool rev=lane>=H;
 int bits=lane&(H-1),v=s,z=0;
 if(active)for(int t=0;t<h;t++){
    int j=(bits>>(h-1-t))&1;
    int x=a[4*v+(rev?2+j:j^d)];
    if(rev){z|=((x&1)^d)<<t;x>>=1;}
    if(x<=s){
      if(!rev&&x==s&&(2*h)%(t+1)==0&&(bits&((1<<(h-1-t))-1))==0){
        int i=atomicAdd(count,1);
        if(i<limit)out[i]=(id<<14)|(bits<<h);
      }
      v=-1;break;
    }
    v=x;
 }
 if(active&&rev){end[bits]=v;code[bits]=z;}
 __syncthreads();
 if(rev||v<0)return;
 for(int j=0;j<H;j++){
    if(end[j]==v){
       int i=atomicAdd(count,1);
       if(i<limit)out[i]=(id<<14)|(bits<<h)|code[j];
    }
 }
}

// A block carries 32 possible initial orientations as 32 bits in each word.
// Every valid orbit contributes support to its vertices in that word.
// The next round keeps a direction only if both periods support all 3 tails.
extern "C" __global__ void support(const int* code,int count,const int* tails,int n,unsigned* result){
 __shared__ unsigned dom[1200],sup[7200],alive,changed;
 int tid=threadIdx.x,w=blockIdx.x;
 for(int g=tid;g<n;g+=blockDim.x){
    unsigned a=g==0?0xaaaaaaaaU:g==1?0xccccccccU:g==2?0xf0f0f0f0U:g==3?0xff00ff00U:g==4?0xffff0000U:g<10?0U-((w>>(g-5))&1U):~0U;
    dom[2*g+1]=a;dom[2*g]=g<10?~a:~0U;
 }
 __syncthreads();
 for(int round=0;round<32;round++){
    for(int i=tid;i<12*n;i+=blockDim.x)sup[i]=0;
    if(tid==0){alive=~0U;changed=0;}
    __syncthreads();
    for(int c=tid;c<count;c+=blockDim.x){
       unsigned lanes=~0U;
       #pragma unroll 2
       for(int j=0;j<14;j++){
          int k=code[c+j*count];
          if(k<0)break;
          lanes&=dom[k>>13];
       }
       if(lanes)for(int j=0;j<14;j++){
          int k=code[c+j*count];
          if(k<0)break;
          atomicOr(&sup[k&8191],lanes);
       }
    }
    __syncthreads();
    unsigned live=~0U,diff=0;
    for(int g=tid;g<n;g+=blockDim.x){
       unsigned x=dom[2*g],y=dom[2*g+1];
       #pragma unroll
       for(int j=0;j<3;j++){
          int a=4*tails[g*3+j];
          x&=sup[a]&sup[a+2];y&=sup[a+1]&sup[a+3];
       }
       diff|=(dom[2*g]^x)|(dom[2*g+1]^y);
       dom[2*g]=x;dom[2*g+1]=y;live&=x|y;
    }
    if(live!=~0U)atomicAnd(&alive,live);
    if(diff)atomicOr(&changed,diff);
    __syncthreads();
    if(!alive||!(changed&alive))break;
    __syncthreads();
 }
 for(int j=tid;j<2*n;j+=blockDim.x)result[w*2*n+j]=dom[j]&alive;
}
