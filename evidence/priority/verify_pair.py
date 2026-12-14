from prepare import *
from collections import Counter
from statistics import median
import json
if not __debug__:raise RuntimeError('Run without -O')
for line in (here/'frozen.sha256').read_text().splitlines():
 h,p=line.split()
 if p=='priority/trial.exe' and not (here.parent/p).exists():
  print('Original binary omitted in source-only distribution. Hash retained for provenance.')
  continue
 assert h==hashlib.sha256((here.parent/p).read_bytes()).hexdigest(),p
rows=[]; results={}
with open('paired.csv')as f,open('paired.txt') as t,open('pair.bin','rb') as g,open('verified.jsonl','w')as dst:
 src=csv.DictReader(f)
 for j,(i,n,es,p,inv,arms) in enumerate(cases(Path(sys.argv[1])),1):
  assert g.read(8)==struct.pack('<ii',n,len(es))
  assert g.read(len(es)*8)==struct.pack('<%di'%(len(es)*2),*(p[v] for e in es for v in e))
  E={(min(a,b),max(a,b))for a,b in es}
  r=dict(graph=i,group='17' if i in hard else '45',first=arms[0])
  for a in arms:
   s=next(src);id_,a_,*q=map(int,next(t).split())
   assert id_==int(s['graph'])==j and a==a_==int(s['disabled']) and int(s['vertices'])==len(q)
   k='full'if a==0 else 'weak';ms=float(s['ms'])
   if q:
    assert len(q)==n and set(q)==set(range(n))
    q=[inv[v] for v in q]
    assert all((min(u,v),max(u,v))in E for u,v in zip(q,q[1:]+q[:1]))
    print(json.dumps(dict(graph=i,arm=k,cycle=[v+1 for v in q]),separators=(',',':')),file=dst)
   r[k]=int(bool(q)and ms<=5000);r[k+'_ms']=ms;r[k+'_branch']=s['branch'];r[k+'_entered']=int(s['entered'])
  rows.append(r)
 assert next(src,None)==None and not t.read() and not g.read(1)
with open('paired_verified.csv','w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for k in ['17','45','all']:
 T=[r for r in rows if k=='all' or r['group']==k]
 print(k,len(T),Counter((r['full'],r['weak'])for r in T))
 for b in ['full','weak']:
  t=[r[b+'_ms']for r in T]
  print(b,sum(r[b]for r in T),round(sum(t)/1000,4),median(t),'miss',[r['graph']for r in T if not r[b]])
print('quad bit outside courses',[(r['graph'],a)for r in rows for a in ['full','weak'] if r[a+'_entered']&8 and r[a+'_branch']!='courses'])
