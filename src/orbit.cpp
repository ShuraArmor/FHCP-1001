#include "orbit.hpp"
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 Device dev;
 ifstream in(argc>1?argv[1]:"graphs.bin",ios::binary);G g;int hits=0;
 auto begin=Clock::now();
 for(int i=1;g.read(in,i);i++){
    if(argc>2&&i<atoi(argv[2]))continue;
    if(argc>3&&i>atoi(argv[3]))break;
    Engine runner{dev};
    V path;
    if(argc>4){
       Field f(g);runner.start=Clock::now();runner.branch="tree";
       if(f.propagate()){
          path=f.tour();
          if(path.empty())path=runner.tree(f);
       }
    }else path=runner.run(g);
    double ms=runner.elapsed();hits+=!path.empty()&&ms<=LIMIT_MS;
    cout<<i<<" "<<runner.branch<<" "<<ms<<" "<<runner.width<<" "<<runner.depth<<" "<<runner.stats.wins<<" "<<runner.stats.imports<<" "<<runner.stats.lessons;
    for(int v:path)cout<<" "<<v;
    cout<<endl;
    if(i%200==0||i==1001)cerr<<i<<" hits="<<hits<<" s="<<chrono::duration<double>(Clock::now()-begin).count()<<endl;
 }
}


