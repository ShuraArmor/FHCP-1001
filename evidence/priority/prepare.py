import csv,random,struct,hashlib,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent
src=here.parent/'mechanism'
def table(name):
 with (here.parent/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
ids=sorted(int(r['graph'])for r in table('all_runs.csv')if r['complete1_branch'] in ['transit','courses'])
hard={int(r['graph'])for r in table('StructHCP-table5-17.csv')}
assert len(ids)==62 and len(hard)==17 and hard<=set(ids)
def cases(root):
 rng=random.Random(89731231)
 for i in ids:
  s=(root/f'graph{i}.hcp').read_text()
  n=int(re.search(r'DIMENSION\s*:\s*(\d+)',s)[1])
  q=[int(x)-1 for x in s.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
  edges=list(zip(q[::2],q[1::2]))
  p=list(range(n));r=random.Random(6142189+i);r.shuffle(p);r.shuffle(edges)
  inv=[0]*n
  for a,b in enumerate(p):inv[b]=a
  arms=[0,26];rng.shuffle(arms)
  yield i,n,edges,p,inv,arms
if __name__=='__main__':
 with open('pair.bin','wb') as f,open('pair.jobs','w')as g:
  for j,(_,n,es,p,inv,arms) in enumerate(cases(Path(sys.argv[1])),1):
   f.write(struct.pack('<ii',n,len(es)))
   f.write(struct.pack('<%di'%(len(es)*2),*(p[x] for e in es for x in e)))
   for a in arms:print(j,a,file=g)
 files=[here/z for z in ['prepare.py','plan.md','pair.bin','pair.jobs','run.ps1','trial.exe']]+sorted(p for p in src.iterdir() if p.suffix in ['.hpp','.cuh'] or p.name=='trial.cpp')+[here.parent/z for z in ['all_runs.csv','StructHCP-table5-17.csv']]
 with open('frozen.sha256','w')as out:
  for p in files:print(hashlib.sha256(p.read_bytes()).hexdigest(),p.relative_to(here.parent).as_posix(),file=out)
