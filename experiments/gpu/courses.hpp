#pragma once
#include "transit.hpp"
#include <omp.h>
struct Courses{
 const Routes& r;
 int n,m,vars=0;
 V group,sign,P,B,part;
 vector<V> triples,periods,components;
 vector<pair<int,V>> modes;
 Courses(const Routes& src):r(src),n(src.n),m(6*n),group(m,-1),sign(m),P(m),B(m),part(m,-1){}
 bool orient(Tm::time_point until){
    for(int x=0;x<m;x++)for(int d:{0,1})if(r.adj[d][x][1]<0)return false;
    for(int i=0;i<m;i++)if(group[i]<0){
       V tri={i};group[i]=vars;
       for(int j=0;j<int(tri.size());j++){
          int a=tri[j],b=r.adj[0][a][sign[a]];
          int v=r.adj[1][b][0]^r.adj[1][b][1]^a;
          if(v==i)break;
          if(group[v]>=0)return false;
          group[v]=vars;sign[v]=(r.adj[0][v][0]==b);tri.push_back(v);
       }
       if(tri.size()!=3)return false;
       triples.push_back(tri);vars++;
    }
    // One bit per alternating six-cycle assigns two complementary permutations.
    // Require all permutation orbits to close after 10 and 14 steps respectively.
    int total=vars;
    vector<V> rules;
    V state(vars,-1),seen(m),path;
    double t0=tic();
    V keys;int offset=0;
    if(mode){
       V a=layout(r,sign);
       keys=(mode==3||mode==5)?accelerator->enumerate(a,m):cpu_halves(a,m,(mode==2||mode==4)?5:1);
       if(mode>=4 && vars>=10 && vars<=600 && keys.size()<=50000){
          Support h(r,group,sign,keys);
          V out=mode==5?h.gpu(*accelerator):h.cpu(mode==4?5:1);
          if(getenv("VERIFY_DOMAIN")&&mode==5&&out!=h.cpu(5))throw runtime_error("inconsistent propagation");
          auto assignment=h.choose(out);
          if(!assignment.empty()){
             for(int i=0;i<m;i++){
                P[i]=r.adj[0][i][sign[i]^assignment[group[i]]];
                B[i]=r.adj[0][i][1^sign[i]^assignment[group[i]]];
             }
             bool ok=true;
             for(int x=0;x<m;x++){
                int v=x;for(int k=1;k<=10;k++){v=P[v];if(k<10&&v==x)ok=false;}
                if(v!=x)ok=false;
                v=x;for(int k=1;k<=14;k++)v=B[v];if(v!=x)ok=false;
             }
             if(ok){found=1;paths=h.sz;cyclic+=tic()-t0;return true;}
          }
       }
    }
    for(int d:{0,1}){
       int k=d?14:10;
       vector<V> cover(m);
       auto rec=[&](auto&& self,int start,int x)->void{
          path.push_back(x);seen[x]=1;
          int g=group[x],old=state[g];
          for(int j=0;j<2;j++)if(old<0||j==old){
             int u=r.adj[0][x][j^sign[x]^d];state[g]=j;
             if(u==start&&k%int(path.size())==0){
                int h=2*total++;
                for(int a:path){
                   cover[a].push_back(h);
                   rules.push_back({h+1,2*group[a]+state[group[a]]});
                }
             }else if(u>start&&!seen[u]&&int(path.size())<k)self(self,start,u);
          }
          state[g]=old;path.pop_back();seen[x]=0;
       };
       if(mode==0){for(int i=0;i<m;i++)rec(rec,i,i);}
       else while(offset<int(keys.size()) && (keys[offset]>>14)<(d+1)*m){
          int code=keys[offset++],start=(code>>14)-d*m,x=start;
          bool closed=false;
          for(int i=k-1;i>=0;i--){
             int j=(code>>i)&1,g=group[x];
             if(seen[x]||(state[g]>=0&&state[g]!=j))break;
             state[g]=j;seen[x]=1;path.push_back(x);
             x=r.adj[0][x][j^sign[x]^d];
             if(x==start){closed=k%int(path.size())==0;break;}
          }
          if(closed){
             int h=2*total++;
             for(int v:path){
               cover[v].push_back(h);
               rules.push_back({h+1,2*group[v]+state[group[v]]});
             }
          }
          for(int v:path){state[group[v]]=-1;seen[v]=0;}
          path.clear();
       }
       for(auto& c:cover){if(c.empty())return false;rules.push_back(move(c));}
    }
    cyclic+=tic()-t0;paths=total-vars;
    if(getenv("CHECK_RULES")){
       static map<int,vector<V>> ref;
       if(!mode)ref[r.n]=rules;
       else if(!ref.count(r.n)||ref.at(r.n)!=rules)throw runtime_error("rule mismatch");
    }
    t0=tic();Waves y(total,42,1);
    for(auto& l:rules){
       int id=y.add(l);if(l.size()==1&&!y.yes(l[0]))y.setlit(l[0],id);
    }
    for(int j=0;j<vars;j++)y.activity[j]+=2,y.up(j);
    auto a=y.run(until);
    orientms+=tic()-t0;if(a.empty())return false;
    for(int i=0;i<m;i++){
       P[i]=r.adj[0][i][sign[i]^a[group[i]]];
       B[i]=r.adj[0][i][1^sign[i]^a[group[i]]];
    }
    for(int x=0;x<m;x++){
       int v=x;for(int k=0;k<10;k++)v=P[v];if(v!=x)return false;
       for(int k=0;k<14;k++)v=B[v];
       if(v!=x)return false;
    }
    return true;
 }
 bool partition(){
    V seen(m),queue;
    for(int x=0;x<m;x++)if(!seen[x]){
       V a;
       for(int j=x;!seen[j];j=P[j])a.push_back(j),seen[j]=1;
       if(a.size()!=10)return false;
       periods.push_back(a);
    }
    for(int x=0;x<m;x++)if(part[x]<0){
       int i=components.size();queue={x};part[x]=i;
       for(int j=0;j<int(queue.size());j++){
          int v=queue[j];
          auto add=[&](int u){if(part[u]<0)part[u]=i,queue.push_back(u);};
          add(P[v]);for(int h=v/6*6;h<v/6*6+6;h++)add(h);
       }
       if(queue.size()>120)return false;
       components.push_back(queue);
       // All full-period covers of this component.
       V used(n),a;
       auto rec=[&](auto&& self)->void{
          int v=-1;
          for(int u:queue)if(!used[u/6]){v=u/6;break;}
          if(v<0){modes.emplace_back(i,a);return;}
          for(int start=6*v;start<6*v+6;start++){
             int old=a.size(),w=start;
             while(!used[w/6]){used[w/6]=1;a.push_back(w);w=P[w];}
             if(w==start)self(self);
             while(int(a.size())>old){used[a.back()/6]=0;a.pop_back();}
          }
       };
       rec(rec);
    }
    return true;
 }
 int trials=0;
 V flexible(Tm::time_point until){
    int h=components.size();if(h>15)return {};
    Sea sea(r,1);
    double t1=tic(); vector<pair<int,int>> ranked;
    for(int mask=1;mask<1<<h;mask++){
       int count=__builtin_popcount(mask),size=0;
       for(int i=0;i<h;i++)if(mask>>i&1)size+=components[i].size()/6;
       int touched=0,inside=0,links=0;
       for(auto& t:triples){
          int nb=0;for(int x:t)nb|=1<<part[x];
          if(__builtin_popcount(nb&mask)>=2){touched|=nb&mask;links++;}
          if(!(nb&~mask)&&__builtin_popcount(nb)>=2)inside++;
       }
       if(touched!=mask)continue;
       int score=10000*abs(2*size-n)+1000*abs(2*count-h)-inside*2-links;
       ranked.emplace_back(score,mask);
    }
    sort(ranked.begin(),ranked.end());rankms+=tic()-t1;t1=tic();
    V ans;atomic<bool>done{false};int calls=0;
    #pragma omp parallel for num_threads(5) schedule(dynamic,1) reduction(+:calls)
    for(int j=0;j<int(ranked.size());j++){
       if(done||Tm::now()>=until)continue;
       auto stop=min(until,Tm::now()+chrono::milliseconds(1350));
       int mask=ranked[j].second;calls++;
       Waves y(m,123,2);sea.init(y);Vessel v(r);
       for(int i=0;i<m;i++)if(!(mask>>part[i]&1))y.add({2*i+1,2*P[i]});
       for(auto& [k,form]:modes)if(mask>>k&1){
          V ban;for(int x:form)ban.push_back(2*x+1);y.add(ban);
       }
       if(v.solve(y,stop,&done)&&!done.exchange(true))ans=move(v.path);
    }
    searchms+=tic()-t1;trials=calls;return ans;
 }
 V join(Tm::time_point until){
    int h=periods.size();
    V ix(m),use(h),busy(n),next=P,ans;
    for(int i=0;i<h;i++)for(int x:periods[i])ix[x]=i;
    auto change=[&](int j,int d){
       use[j]+=d;for(int x:periods[j])busy[x/6]+=d;
    };
    auto legal=[&](int j){
       bool ok=true;for(int x:periods[j])if(++busy[x/6]>1)ok=false;
       for(int x:periods[j])--busy[x/6];
       return ok;
    };
    vector<V> link(h);V valid(h);
    for(int i=0;i<h;i++)valid[i]=legal(i);
    for(int j=0;j<int(triples.size());j++){
       auto& t=triples[j];bool ok=true;
       for(int x:t){int i=ix[x];if(!legal(i))ok=false;change(i,1);}
       for(int x:t)change(ix[x],-1);
       if(ok)for(int x:t)link[ix[x]].push_back(j);
    }
    int start=-1,low=INT_MAX;
    for(int i=0;i<n;i++){
       int score=0;
       for(int k=i*6;k<i*6+6;k++)if(valid[ix[k]])score+=link[ix[k]].size();
       if(score<low)start=6*i,low=score;
    }
    unordered_set<string> known;
    auto rec=[&](auto&& self,int num)->bool{
       if(Tm::now()>until||known.size()>200000)return false;
       string key;for(int i=0;i<h;i++)if(use[i])key+=char(i);
       if(!known.insert(key).second)return false;
       if(num*10==n){
          V path;int u=-1;
          for(int i=0;i<h;i++)if(use[i]){u=periods[i][0];break;}
          int v=u;do{path.push_back(v);v=next[v];}while(v!=u&&int(path.size())<n);
          if(v==u&&int(path.size())==n){ans=move(path);return true;}
          return false;
       }
       for(int i=0;i<h;i++)if(use[i])for(int j:link[i]){
          auto& t=triples[j];bool ok=true;
          for(int x:t)if(ix[x]!=i&&!legal(ix[x]))ok=false;
          if(!ok)continue;
          for(int x:t){if(ix[x]!=i)change(ix[x],1);next[x]=B[x];}
          if(self(self,num+2))return true;
          for(int x:t){if(ix[x]!=i)change(ix[x],-1);next[x]=P[x];}
       }
       return false;
    };
    for(int k=start;k<start+6;k++)if(valid[ix[k]]){
       change(ix[k],1);if(rec(rec,1))break;change(ix[k],-1);
    }
    trials=known.size();return ans;
 }
 V solve(Tm::time_point until){
    if(n<10||n>300||n%10||!orient(until)||!partition())return {};
    if(n/10%2){
       exercised|=8;
       if(!(disableMask&8)){
          double t2=tic();auto a=join(until);searchms+=tic()-t2;if(!a.empty()){merges+=(n/10-1)/2;return a;}
       }
    }
    exercised|=16;
    if(disableMask&16){
       Sea sea(r,1);V ans;atomic<bool> done{false};
       #pragma omp parallel for num_threads(5) schedule(static,1)
       for(int j=0;j<5;j++){
          Waves y(m,123+j*1301,j%4);sea.init(y);Vessel v(r);
          if(v.solve(y,until,&done)&&!done.exchange(true))ans=move(v.path);
       }
       return ans;
    }
    return flexible(until);
 }
};


