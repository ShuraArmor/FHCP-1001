#include <atomic>
int disableMask=0;
std::atomic<int> exercised{0},vCuts{0},merges{0};
#include "../mechanism/cuts.hpp"
#include "../mechanism/courses.hpp"
int main(int argc,char** argv){
 if(argc!=2)return 2;
 ifstream tab("../StructHCP-table5-17.csv");
 string s;getline(tab,s);
 cout<<"graph,n,piece_size,regions,folded_regions,canonical,cycles10,groups,forms\n";
 while(getline(tab,s)){
   int i=stoi(s.substr(1));ifstream file(string(argv[1])+"/graph"+to_string(i)+".hcp");assert(file);
   G g{};g.id=i;
   while(getline(file,s)){
     if(s.find("DIMENSION")==0)g.n=stoi(s.substr(s.find(':')+1));
     if(s.find("EDGE_DATA_SECTION")==0)break;
   }
   g.adj.resize(g.n); int a,b;
   while(file>>a && a>0 && file>>b){--a;--b;g.E.emplace_back(a,b);g.adj[a].push_back(g.m);g.adj[b].push_back(g.m++);}
   Cuts c(g); auto pieces=split(g,c);int num=0;
   for(auto& p:pieces)if(p.real>1){
     Field x(p.g);assert(x.propagate());
     if(!x.tour().empty() || count(x.used.begin(),x.used.end(),0)|| *max_element(x.freec.begin(),x.freec.end())!=4)continue;
     Transit t(x);if(!t.valid)continue;
     auto& r=t.all; string name=to_string(i)+"_"+to_string(num++);
     auto save=[&](string pre,const Routes& q){
       ofstream out(pre+name+".txt");
       for(auto [u,v]:q.adj[0])out<<min(u,v)<<" "<<max(u,v)<<"\n";
     };
     save("raw",r);
     Routes q=r,h; V order;int rev=0;
     if(Labels(r).anchors().size()==4&&Labels(r).involution(r.flip))q=r.fold();
     bool ok=Labels(q).canonical(h,order,rev);
     if(ok)save("canonical",h);
     Courses z(r);
     if(r.n%10==0&&r.n<=300&&z.orient(Tm::now()+chrono::seconds(4)))z.partition();
     cout<<i<<","<<g.n<<","<<p.real<<","<<r.n<<","<<q.n<<","<<ok<<","<<z.periods.size()<<","<<z.components.size()<<","<<z.modes.size()<<endl;
   }
 }
}
