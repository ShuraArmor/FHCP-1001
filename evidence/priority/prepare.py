"""Reconstruct the paired study inputs and trial order for verification."""
import csv,random,struct,hashlib,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent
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
