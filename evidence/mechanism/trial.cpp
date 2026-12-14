#include <atomic>
int disableMask=0;
std::atomic<int> exercised{0},vCuts{0},globalCuts{0},localCuts{0},merges{0};
#include "orbit.hpp"
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 Device dev;
 if(argc<3)return 2;
 ifstream in(argv[1],ios::binary);G g;
 ofstream out(string(argv[2])+".txt");
 ofstream info(string(argv[2])+".csv");
 info<<"graph,disabled,entered,branch,ms,vertices,vessel_cuts,local_cuts,global_cuts,merges,imports,work\n";
 map<int,vector<int>> schedule;
 if(argc>3){ifstream f(argv[3]);int i,b;while(f>>i>>b)schedule[i].push_back(b);}
 for(int i=1;g.read(in,i);i++){
    if(argc==3)schedule[i]={0};
    for(int mask:schedule[i]){
       disableMask=mask;exercised=0;vCuts=0;globalCuts=0;localCuts=0;merges=0;
       Engine runner{dev};
       V path=runner.run(g);
       double ms=runner.elapsed();
       info<<i<<","<<mask<<","<<exercised<<","<<runner.branch<<","<<fixed<<setprecision(6)<<ms<<","<<path.size()<<","<<vCuts<<","<<localCuts<<","<<globalCuts<<","<<merges<<","<<runner.stats.imports<<","<<runner.stats.lessons<<endl;
       out<<i<<" "<<mask;
       for(int v:path)out<<" "<<v;
       out<<endl;
    }
 }
}
