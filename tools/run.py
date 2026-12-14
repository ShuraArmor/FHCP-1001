"""Run compiled solvers in fresh working directories. Save new logs separately."""
from pathlib import Path
import argparse, csv, os, re, shutil, struct, subprocess, sys
root = Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
ap.add_argument('graphs',type=Path)
ap.add_argument('target',choices=['original','permuted','gpu'])
ap.add_argument('--out',type=Path,default=root/'out')
ap.add_argument('--canonical',action='store_true',help='Normalize full-set inputs with igraph 1.0.0')
opt=ap.parse_args()
if opt.canonical and opt.target=='gpu':
    ap.error('--canonical applies to original and permuted full-set runs')
if not __debug__:raise SystemExit('Enable assertions')
graphs=opt.graphs.resolve()
dst=opt.out.resolve()/opt.target
dst.mkdir(parents=True,exist_ok=False)
tools=root/'tools'
source=root/('experiments/gpu' if opt.target=='gpu' else 'src')
for p in source.iterdir():
    if p.suffix in {'.cuh','.cu','.exe'}:shutil.copyfile(p,dst/p.name)
os.environ['OMP_WAIT_POLICY']='PASSIVE'

def run(args,log=None,env=None):
    print('Running',args[0],flush=True)
    if log:
        with (dst/log).open('wb')as f:
            subprocess.run(args,cwd=dst,check=True,stdout=f,env=env)
    else:
        subprocess.run(args,cwd=dst,check=True,env=env)

if opt.target=='gpu':
    selected=list(csv.DictReader((root/'evidence/StructHCP-table5-17.csv').open()))
    edges={}
    with (dst/'graphs17.bin').open('wb')as out:
        for row in selected:
            i=int(row['graph'])
            s=(graphs/f'graph{i}.hcp').read_text()
            n=int(re.search(r'DIMENSION\s*:\s*(\d+)',s)[1])
            a=[int(x)-1 for x in s.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
            assert len(a)==2*int(row['edges']) and n==int(row['n'])
            edges[i]=(n,{tuple(sorted(e))for e in zip(a[::2],a[1::2])})
            out.write(struct.pack('<%di'%(len(a)+3),i,n,len(a)//2,*a))
    for name,reps,target,modes in [('repeat',24,960,[0,3,4,5,6]),('all',1,0,[0,5]),('crosscheck',1,0,[5])]:
        env=os.environ.copy()
        env.pop('CHECK_RULES',None)
        env.pop('VERIFY_DOMAIN',None)
        if name=='crosscheck':env['VERIFY_DOMAIN']='1'
        run([dst/'bench.exe',name,str(reps),str(target),*map(str,modes)],env=env)
        need={(i,r,m)for i in edges if not target or target==i for r in range(reps)for m in modes}
        hits=0
        for line in (dst/(name+'.txt')).read_text().splitlines():
            i,j,m,*path=map(int,line.split())
            need.remove((i,j,m))
            if not path:continue
            n,E=edges[i]
            assert sorted(path)==list(range(n))
            assert all(tuple(sorted(e)) in E for e in zip(path,path[1:]+path[:1]))
            hits+=1
        assert not need
        print(name,hits,'valid tours')
else:
    k='complete1'if opt.target=='original'else 'complete_perm'
    run([sys.executable,source/'recheck.py',graphs])
    file='graphs.bin'
    if opt.target=='permuted':
        file='perm.bin'
        run([sys.executable,tools/'shuffle_inputs.py','graphs.bin',file])
    if opt.canonical:
        from canonical import normalize, restore
        maps=normalize(dst/file,dst/'canonical.bin')
        run([dst/'complete.exe','canonical.bin'],'canonical_tours.txt')
        restore(maps,dst/'canonical_tours.txt',dst/(k+'.txt'),dst/'canonical.csv')
    else:
        run([dst/'complete.exe',file],k+'.txt')
    run([sys.executable,tools/'audit_runs.py',graphs,'15000','report',k])
