"""Check a JSONL file of cycles against the original graph1.hcp ... graph1001.hcp.
Usage: python check_cycles.py PATH_TO_FHCP five_cycles.jsonl
No solver, CUDA, or third party packages required.
"""
from pathlib import Path
import json,re,sys
def check(directory,filename):
    root=Path(directory)
    seen=set()
    for line in Path(filename).open(encoding='utf-8-sig'):
        row=json.loads(line)
        k=row['graph'];w=row['cycle']
        if type(k) is not int or k in seen or not 1<=k<=1001:
            raise ValueError(f'invalid or duplicate graph id {k}')
        src=(root/f'graph{k}.hcp').read_text()
        n=int(re.search(r'DIMENSION\s*:\s*(\d+)',src)[1])
        if len(w)!=n or any(type(v)is not int for v in w) or set(w)!=set(range(1,n+1)):
            raise ValueError(f'graph {k} does not visit all vertices exactly once')
        q=list(map(int,src.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()))
        if len(q)%2:raise ValueError(f'graph {k} has malformed edge data')
        edges={tuple(sorted(e))for e in zip(q[::2],q[1::2])}
        for u,v in zip(w,w[1:]+w[:1]):
            if tuple(sorted((u,v)))not in edges:raise ValueError(f'graph {k} has no edge {u} {v}')
        seen.add(k)
    if not seen:raise ValueError('no cycles')
    print(filename,len(seen),'valid cycles')
    return seen
if __name__=='__main__':
    for name in sys.argv[2:]:check(sys.argv[1],name)
