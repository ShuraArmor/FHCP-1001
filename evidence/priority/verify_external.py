from prepare import *
from collections import Counter
import json
if not __debug__:raise RuntimeError('assertions required')
assert hashlib.sha256(Path('portfolio.py').read_bytes()).hexdigest()==Path('portfolio.sha256').read_text().strip().lower()
D={int(r['graph']):r for r in csv.DictReader(open('hcup_run.csv'))}
for tag,prefix,worker,workers in [('portfolio','portfolio','worker',set(range(5))),('lkh_run','lkh_logs','seed',{71,179,509})]:
 R=list(csv.DictReader(open(tag+'.csv')))
 logs=[json.loads(l)for l in open(prefix+'.jsonl')]
 assert len(R)==len(logs)==len(workers)*20
 assert {(int(r['graph']),int(r[worker])) for r in R}=={(i,j) for i in hard|{1,2,3}for j in workers}
 for row,log in zip(R,logs):
  i=int(row['graph'])
  assert (i,int(row[worker]))==(log['graph'],log[worker]) and row['input_sha256']==D[i]['input_sha256']
  state=row['status']
  if i<=3:assert state=='valid'
  if state=='timeout':
   assert float(row.get('elapsed',row.get('elapsed_process')))>=float(row['budget_s'])-.01
  else:
   assert state in ('valid','late','no_model')
   if state=='no_model':
    assert 'LKH_MS='in log['log']; continue
   if i<=3:
    data=(Path(sys.argv[1])/f'graph{i}.hcp').read_text()
    n=int(re.search(r'DIMENSION\s*:\s*(\d+)',data)[1])
    L=list(map(int,data.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()))
    edges={tuple(sorted(e))for e in zip(L[::2],L[1::2])}
   else:
    _,n,es,p,inv,_=next(z for z in cases(Path(sys.argv[1])) if z[0]==i)
    edges={tuple(sorted([p[u]+1,p[v]+1]))for u,v in es}
   if worker=='worker':q=list(map(int,next(x[6:]for x in log['log'].splitlines()if x.startswith('MODEL:')).split()))
   else:q=[int(x)+1 for x in re.search(r'CYCLE (.*)',log['log'])[1].split()]
   assert sorted(q)==list(range(1,n+1)) and all(tuple(sorted(e)) in edges for e in zip(q,q[1:]+q[:1]))
 print(tag,Counter(r['status'] for r in R if int(r['graph'])in hard), 'controls passed',3*len(workers))
