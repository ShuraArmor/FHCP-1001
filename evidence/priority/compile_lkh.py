from pathlib import Path
import re,subprocess
root=Path('vendor/LKH-2.0.12/SRC')
src=(root/'Makefile').read_text().split('_OBJ =',1)[1].split('OBJ =',1)[0]
files=[str(root/(x+'.c')) for x in re.findall(r'([a-zA-Z0-9_]+)\.o',src)]
assert len(files)>80 and all(Path(x).exists() for x in files)
Path('measure.c').write_text('''#include <windows.h>
#include <stdio.h>
extern int lkh_main(int,char**);
static LARGE_INTEGER freq,t0,t1;
void first_tour(int *tour,int n){
    QueryPerformanceCounter(&t1);
    fprintf(stderr,"FIRST_MS=%.6f\\n",1000.*(t1.QuadPart-t0.QuadPart)/freq.QuadPart);
    fprintf(stderr,"CYCLE");
    for(int i=1;i<=n;i++)fprintf(stderr," %d",tour[i]-1);
    fprintf(stderr,"\\n");
    exit(0);
}
int main(int argc,char** argv){
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t0);
    int rc=lkh_main(argc,argv);
    QueryPerformanceCounter(&t1);
    fprintf(stderr,"LKH_MS=%.6f\\n",1000.*(t1.QuadPart-t0.QuadPart)/freq.QuadPart);
    return rc;
}
''')
orig=root/'WriteTour.c'
source=orig.read_text()
hook='    if (FileName == 0)'
assert hook in source
Path('timed_write.c').write_text(source.replace(hook, '''    if (Cost==0 && ProblemType==HCP) {
        extern void first_tour(int*,int);
        first_tour(Tour,Dimension);
    }
'''+hook,1))
files[files.index(str(orig))]='timed_write.c'
subprocess.run(['gcc','-O3','-c','measure.c','-o','timer.o'],check=True)
subprocess.run(['gcc','-O3','-std=gnu11','-fcommon','-Dmain=lkh_main','-DTWO_LEVEL_TREE','-I'+str(root/'INCLUDE'),*files,'timer.o','-o','LKHtimed.exe','-lm'],check=True)
