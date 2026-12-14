#include <bits/stdc++.h>
using namespace std;
int disableMask=0;
atomic<int> exercised{0},vCuts{0},localCuts{0},globalCuts{0},merges{0};
double tic(){return chrono::duration<double,milli>(chrono::steady_clock::now().time_since_epoch()).count();}
double cyclic,orientms,rankms,searchms;
int mode=0,paths,found;
#include "halves.hpp"
#include "support.hpp"
#include "orbit.hpp"
int main(int argc,char**argv){
 if(argc<3)return 2;
 ifstream inp("graphs17.bin",ios::binary);vector<G> graphs;
 int id;
 while(inp.read((char*)&id,4)){G g;if(!g.read(inp,id))return 3;graphs.push_back(move(g));}
 double start=tic();Device dev;cerr<<"CUDA init "<<tic()-start<<endl;
 unique_ptr<PathsGpu> extra;
 for(int j=4;j<argc;j++)if(stoi(argv[j])==3||stoi(argv[j])==5){
    double q=tic();extra=make_unique<PathsGpu>();accelerator=extra.get();cerr<<"Extra init "<<tic()-q<<endl;break;
 }
 ofstream info(string(argv[1])+".csv"),tours(string(argv[1])+".txt");
 info<<"id,rep,mode,branch,ms,enum_ms,after_enum_ms,rank_ms,core_search_ms,paths,valid,merged,work,propagated\n";
 for(int rep=0;rep<stoi(argv[2]);rep++)for(auto &g:graphs){
    if(argc>=4&&stoi(argv[3])>0&&g.id!=stoi(argv[3]))continue;
    int count=argc>4?argc-4:1;
    for(int b=0;b<count;b++){
       mode=argc>4?stoi(argv[4+((rep+g.id+b)%count)]):0;
       exercised=vCuts=globalCuts=localCuts=merges=0;paths=found=0;
       cyclic=orientms=rankms=searchms=0;
       Engine runner{dev};auto q=runner.run(g);double ms=runner.elapsed();
       info<<fixed<<setprecision(5)<<g.id<<","<<rep<<","<<mode<<","<<runner.branch<<","<<ms<<","<<cyclic<<","<<orientms<<","<<rankms<<","<<searchms<<","<<paths<<","<<q.size()<<","<<merges<<","<<runner.stats.lessons<<","<<found<<endl;
       tours<<g.id<<" "<<rep<<" "<<mode;for(int v:q)tours<<" "<<v;tours<<endl;
    }
 }
 return 0;
}
