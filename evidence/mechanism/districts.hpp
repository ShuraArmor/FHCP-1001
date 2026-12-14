#pragma once
#include "switches.hpp"
#include <omp.h>
struct Districts:SwitchNet{
 using T=chrono::steady_clock;
 using SwitchNet::SwitchNet;
 int nextto(int v,int e)const{return v^region[wires[e].x]^region[wires[e].y];}
 vector<V> areas;
 V area;
 bool splitNet(){
   if(!valid||nodes.size()<100)return false;
   V p(f.n),sz(f.n,1),seen(f.n);
   iota(p.begin(),p.end(),0);
   auto root=[&](int x){while(p[x]!=x)x=p[x]=p[p[x]];return x;};
   auto dfs=[&](auto&& self,int s,int v,int prev,int depth)->bool{
      bool ok=false;seen[v]=1;
      for(int e:adj[v])if(e!=prev){
         int u=nextto(v,e);
         if(u==s||(depth<5&&u>s&&!seen[u]&&self(self,s,u,e,depth+1))){
            ok=true;int a=root(v),b=root(u);
            if(a!=b)p[a]=b,sz[b]+=sz[a];
         }
      }
      seen[v]=0;return ok;
   };
   for(int s:nodes)dfs(dfs,s,s,-1,0);
   V seed(f.n,-1);vector<V> cores;
   for(int s:nodes)if(root(s)==s&&sz[s]>=48){
      seed[s]=cores.size();cores.emplace_back();
   }
   if(cores.size()<2||cores.size()>128)return false;
   for(int s:nodes)if((seed[s]=seed[root(s)])>=0)cores[seed[s]].push_back(s);
   area.assign(f.n,-1);
   // Unit edge capacity. After the last augmentation, the source side
   // of the residual graph is the inclusion-minimal isolating cut.
   for(int i=0;i<int(cores.size());i++){
      V flow(wires.size()),at(f.n),q;
      for(int iter=0;;iter++){
         if(iter>10)return false;
         q=cores[i];fill(at.begin(),at.end(),-1);
         for(int s:q)at[s]=-2;
         int end=-1;
         for(int j=0;j<int(q.size())&&end<0;j++){
            int v=q[j];
            for(int e:adj[v]){
               int u=nextto(v,e);
               if(at[u]!=-1||flow[e]==(v<u?1:-1))continue;
               q.push_back(u);at[u]=e;
               if(seed[u]>=0){end=u;break;}
            }
         }
         if(end<0)break;
         while(at[end]!=-2){
            int e=at[end],v=nextto(end,e);
            flow[e]+=(v<end?1:-1);end=v;
         }
      }
      for(int v:q){if(area[v]!=-1)return false;area[v]=i;}
      areas.push_back(move(q));
   }
   for(int v:nodes)if(area[v]<0){
       int i=areas.size();V q={v};area[v]=i;
       for(int j=0;j<int(q.size());j++)for(int e:adj[q[j]]){
          int u=nextto(q[j],e);
          if(area[u]<0)area[u]=i,q.push_back(u);
       }
       areas.push_back(move(q));
   }
   return true;
 }
 struct Choice{V val,cc;};
 struct Block{V edges,border;vector<Choice> choices;int calls=0,conf=0;};
 vector<Block> blocks;
 void options(int i,T::time_point until){
   Block& b=blocks[i];
   V idx(wires.size(),-1);
   vector<V> eq;
   for(int v:areas[i]){
      V c;
      for(int e:adj[v]){
         if(idx[e]<0){
            idx[e]=b.edges.size();b.edges.push_back(e);
            if(area[nextto(v,e)]!=i)b.border.push_back(e);
         }
         auto a=wires[e];int x=region[a.x]==v?a.x:a.y;
         if(slot[x]!=0)c.push_back(2*idx[e]+(slot[x]!=2));
      }
      if(c.size()!=3)return;
      eq.push_back(move(c));
   }
   if(b.border.size()>9||b.border.size()<2)return;
   Waves y(b.edges.size(),42,2);
   for(auto& c:eq){
      y.add(c);
      for(int j=0;j<3;j++)for(int k=0;k<j;k++)y.add({c[j]^1,c[k]^1});
   }
   for(int e:b.edges)if(wires[e].edge<0)y.setlit(2*idx[e],-1);
   V seen(f.n),q,cut,cc;
   auto require=[&](V& c){
      int k=0;
      for(int x:c){if(y.yes(x))return true;if(!y.no(x))c[k++]=x;}
      if(!k)return false;
      c.resize(k);int id=y.add(c);if(k==1)y.setlit(c[0],id);return true;
   };
   while(T::now()<until){
      V val=y.run(until,nullptr,80000);b.conf=y.conflicts;
      if(val.empty())break;
      b.calls++;y.undo(0);
      int count=0;bool closed=false;
      for(int v:areas[i])seen[v]=0;
      for(int v:areas[i])if(!seen[v]){
         q={v};seen[v]=++count;bool open=false;
         for(int j=0;j<int(q.size());j++)for(int e:adj[q[j]])if(!val[idx[e]]){
            int u=nextto(q[j],e);
            if(area[u]!=i)open=true;
            else if(!seen[u])seen[u]=count,q.push_back(u);
         }
         if(!open){
            closed=true;localCuts++;
            if(disableMask&32)continue;
            cut.clear();
            for(int x:q)for(int e:adj[x])if(seen[nextto(x,e)]!=count)cut.push_back(2*idx[e]);
            if(!require(cut))return;
         }
      }
      if(closed){
         if(disableMask&32){
            cut.clear();
            for(int j=0;j<int(val.size());j++)cut.push_back(2*j+(val[j]^1));
            if(!require(cut))return;
         }
         continue;
      }
      cut.clear();cc.clear();
      for(int e:b.border){
         int v=region[wires[e].x];
         if(area[v]!=i)v=nextto(v,e);
         cc.push_back(val[idx[e]]?0:seen[v]);
         cut.push_back(2*idx[e]+(val[idx[e]]^1));
      }
      b.choices.push_back({move(val),cc});
      if(!require(cut))return;
   }
 }
 int attempts=0;
 V solveDistrict(T::time_point until){
    if(!splitNet())return {};
    exercised|=32;
    int n=areas.size();blocks.resize(n);
    #pragma omp parallel for num_threads(5) schedule(dynamic,1)
    for(int i=0;i<n;i++)options(i,until);
    V offset(n),ans,owner(wires.size(),-1),local(wires.size(),-1);
    int m=wires.size();
    for(int i=0;i<n;i++){
       if(blocks[i].choices.empty())return {};
       offset[i]=m;m+=blocks[i].choices.size();
    }
    int base=wires.size();V boundary(base,-1);
    int num=0;
    for(auto& b:blocks)for(int e:b.border)if(boundary[e]<0)boundary[e]=num++;
    exercised|=4; Waves y(m-base+num,42,2);
    for(int i=0;i<n;i++){
       auto& b=blocks[i];V some;
       offset[i]-=base-num;
       for(int k=0;k<int(b.edges.size());k++)owner[b.edges[k]]=i,local[b.edges[k]]=k;
       for(int j=0;j<int(b.choices.size());j++){
          int l=2*(offset[i]+j);some.push_back(l);
          for(int k=0;k<j;k++)y.add({l^1,2*(offset[i]+k)+1});
          for(int k=0;k<int(b.border.size());k++)y.add({l^1,2*boundary[b.border[k]]+(b.choices[j].cc[k]==0)});
       }
       y.add(some);if(some.size()==1)y.setlit(some.front(),-1);
    }
    V out(base),seen(f.n),q;
    while(T::now()<until){
       auto val=y.run(until);if(val.empty())break;
       attempts++;y.undo(0);
       for(int i=0;i<n;i++){
          auto& b=blocks[i];
          for(int j=0;j<int(b.choices.size());j++)if(!val[offset[i]+j]){
             for(int k=0;k<int(b.edges.size());k++)out[b.edges[k]]=b.choices[j].val[k];
          }
       }
       fill(seen.begin(),seen.end(),-1);
       for(int s:nodes)if(seen[s]<0){
          q={s};seen[s]=s;
          for(int j=0;j<int(q.size());j++)for(int e:adj[q[j]])if(!out[e]){
              int u=nextto(q[j],e);
              if(seen[u]<0)seen[u]=s,q.push_back(u);
          }
          if(q.size()==nodes.size())return expand(out);
          if(q.size()*2>nodes.size())continue;
          globalCuts++;
          if(disableMask&4){
             V ban;
             for(int j=num;j<int(val.size());j++)if(!val[j]&&!y.no(2*j+1))ban.push_back(2*j+1);
             if(ban.empty())return {};
             int id=y.add(ban);if(ban.size()==1)y.setlit(ban[0],id);
             break;
          }
          V cut;
          for(int v:q)for(int e:adj[v])if(seen[nextto(v,e)]!=s){
             if(boundary[e]>=0)cut.push_back(2*boundary[e]);
             else{
                int i=owner[e];auto& b=blocks[i];
                for(int j=0;j<int(b.choices.size());j++)if(!b.choices[j].val[local[e]])cut.push_back(2*(offset[i]+j));
             }
          }
          sort(cut.begin(),cut.end());cut.erase(unique(cut.begin(),cut.end()),cut.end());
          V c;bool skip=false;
          for(int l:cut){
             if(y.yes(l)){skip=true;break;}
             if(!y.no(l))c.push_back(l);
          }
          if(skip)continue;
          if(c.empty())return {};
          int id=y.add(c);if(c.size()==1)y.setlit(c[0],id);
       }
    }
    return {};
 }
};

