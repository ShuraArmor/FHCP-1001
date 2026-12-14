#include "../mechanism/field.hpp"
#include "../mechanism/canon.hpp"
Routes readfile(int id){
 ifstream in("raw"+to_string(id)+"_0.txt");
 V a;int x;while(in>>x)a.push_back(x);
 assert(a.size()==1680);
 Routes r;r.init(140);
 for(int i=0;i<840;i++)for(int j=0;j<2;j++)assert(r.link(i,a[i*2+j]));
 return r;
}
int main(){
 auto a=readfile(788);
 auto src=Labels(a).colors(0);
 cout<<"rooted color count "<<*max_element(src.begin(),src.end())<<endl;
 for(int id:{937,951,954,981,987,994}){
  auto b=readfile(id);bool ok=false;
  for(int d=0;d<2&&!ok;d++)for(int i=0;i<840;i++){
   auto t=Labels(b).colors(i,d);V inv(841),p(840);
   for(int j=0;j<840;j++)inv[t[j]]=j;
   for(int j=0;j<840;j++)p[j]=inv[src[j]];
   if(set<int>(p.begin(),p.end()).size()!=840)continue;
   bool pass=true;
   for(int j=0;j<840;j++){
     if(p[j]/6!=p[j/6*6]/6)pass=false;
     for(auto w:a.adj[0][j]){
       auto u=b.adj[d][p[j]];if(p[w]!=u[0]&&p[w]!=u[1])pass=false;
     }
   }
   if(!pass)continue;
   cout<<"match "<<id<<" root "<<i<<" reversed "<<d<<endl;
   ofstream out("map"+to_string(id)+".txt");out<<d<<endl;for(int j:p)out<<j<<" ";out<<endl;
   ok=true;break;
  }
  if(!ok)cout<<"unmatched "<<id<<endl;
 }
}

