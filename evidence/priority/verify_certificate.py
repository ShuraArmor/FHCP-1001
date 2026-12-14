from pathlib import Path
import json
if not __debug__:raise RuntimeError('assertions required')
P,B,ring=[list(map(int,x.split())) for x in Path('certificate960.txt').read_text().splitlines()]
pairs=[list(map(int,x.split()))for x in Path('../core17/raw960_0.txt').read_text().splitlines()]
m=1260
assert len(pairs)==m and sorted(P)==sorted(B)==list(range(m))
assert all(sorted([P[i],B[i]])==a for i,a in enumerate(pairs))
assert sorted(x//6 for x in ring)==list(range(210))
def cycles(A,S,length=None):
 out=[];seen=set()
 for i in sorted(S):
  if i in seen:continue
  x=i;c=[]
  while x not in seen:
   assert x in S
   seen.add(x);c.append(x);x=A[x]
  assert x==i and (length is None or len(c)==length)
  out.append(c)
 return out
inv={v:i for i,v in enumerate(P)}
rho=[inv[b] for b in B]
cycles(P,set(range(m)),10)
assert all(14%len(c)==0 for c in cycles(B,set(range(m))))
cycles(rho,set(range(m)),3)
S=set(ring)
initial=cycles(P,S,10)
F=dict(zip(ring,ring[1:]+ring[:1]))
D={i for i in S if F[i]!=P[i]}
assert all(F[i]==B[i]for i in D)
moves=cycles(rho,D,3)
assert len(initial)==21 and len(moves)==10
cur=P[:];seq=[21];rows=[]
for trip in moves:
 C=cycles(cur,S)
 L={v:k for k,c in enumerate(C)for v in c}
 assert len({L[v]for v in trip})==3
 for x in trip:cur[x]=B[x]
 seq.append(len(cycles(cur,S)))
 rows.append(dict(triple=trip,cycle_count=seq[-1]))
assert seq==list(range(21,0,-2))and all(cur[x]==F[x]for x in S)
print('verified 960',seq)
Path('certificate960.json').write_text(json.dumps(dict(initial=initial,moves=rows,final=ring),indent=1))
