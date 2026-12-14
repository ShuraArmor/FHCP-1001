from prepare import *
import json
if not __debug__:raise RuntimeError('assertions required')
D={int(r['graph']):r for r in csv.DictReader(open('hcup_run.csv'))}
logs={z['graph']:z['log'] for z in map(json.loads,open('hcup_logs.jsonl'))}
assert set(D)==set(logs)==hard|{1,2,3}
for i,n,es,p,inv,_ in cases(Path(sys.argv[1])):
 if i not in hard:continue
 body=''.join(f'{p[u]+1} {p[v]+1}\n'for u,v in es)
 raw=f'NAME : graph{i}.hcp\nTYPE : HCP\nDIMENSION : {n}\nEDGE_DATA_FORMAT : EDGE_LIST\nEDGE_DATA_SECTION\n'+body+'-1\nEOF\n'
 assert hashlib.sha256(raw.encode()).hexdigest()==D[i]['input_sha256']
for i,r in D.items():
 if r['status']=='timeout':
  assert i in hard and float(r['elapsed'])>=10 and r['return']=='killed'
 else:
  assert r['status']=='valid' and r['return']=='0'
  if i<4:
   data=(Path(sys.argv[1])/f'graph{i}.hcp').read_text()
   n=int(re.search(r'DIMENSION\s*:\s*(\d+)',data)[1])
   L=list(map(int,data.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()))
   edges={tuple(sorted(e))for e in zip(L[::2],L[1::2])}
  else:
   _,n,es,p,inv,_=next(z for z in cases(Path(sys.argv[1])) if z[0]==i)
   edges={tuple(sorted([p[u]+1,p[v]+1])) for u,v in es}
  q=list(map(int,next(x[6:]for x in logs[i].splitlines()if x.startswith('MODEL:')).split()))
  assert sorted(q)==list(range(1,n+1)) and all(tuple(sorted(e))in edges for e in zip(q,q[1:]+q[:1]))
print('Same ordered edge lists verified for 17 cases. Controls valid. Hard successes',sum(D[i]['status']=='valid'for i in hard))
