"""Independent, standard-library audit of source graphs, timing and raw tours."""
from pathlib import Path
from statistics import median
import sys,random,json,csv,re,struct,hashlib,array
from collections import Counter
def verify(root,names,limit,prefix):
    if not __debug__:raise RuntimeError("Run without -O")
    dirs=Path(root)
    raw={key:open(key+'.txt') for key in names}
    rng=random.Random(20261213)
    reports=[]
    rings={k:open(k+'_cycles.jsonl','w')for k in names}
    for i in range(1,1002):
        data=(dirs/f'graph{i}.hcp').read_text()
        n=int(re.search(r'DIMENSION\s*:\s*(\d+)',data)[1])
        q=[int(x)-1 for x in data.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
        assert len(q)%2==0
        edges=list(zip(q[::2],q[1::2]))
        p=list(range(n));rng.shuffle(p);rng.shuffle(edges)
        inv=[0]*n
        for u,v in enumerate(p):inv[v]=u
        E={min(u,v)*n+max(u,v)for u,v in edges}
        row=dict(graph=i,n=n,edges=len(edges))
        for key,src in raw.items():
            k,branch,ms,w,d,win,imports,work,*path=src.readline().split()
            assert int(k)==i and float(ms)>=0
            if path:
                path=list(map(int,path))
                assert len(path)==n and set(path)==set(range(n)),(key,i,'vertices')
                if key.endswith('_perm'):path=[inv[v]for v in path]
                assert all(min(u,v)*n+max(u,v) in E for u,v in zip(path,path[1:]+path[:1])),(key,i,'edge')
            cap=limit if key.startswith('complete') else 5000
            row[key+'_attempts']=int(w) if key.startswith('complete') else 1
            hit=bool(path) and float(ms)<=cap
            row[key]=int(hit);row[key+'_ms']=float(ms);row[key+'_branch']=branch
            if hit:
                rings[key].write(json.dumps(dict(graph=i,cycle=[x+1 for x in path]),separators=(',',':'))+'\n')
        reports.append(row)
    assert all(not src.read(1)for src in raw.values())
    for f in rings.values():f.close()
    for key in names:
        ms=[r[key+'_ms']for r in reports if r[key]]
        print(key,len(ms),'limit_ms',limit if key.startswith('complete') else 5000,'sum_s',round(sum(r[key+'_ms']for r in reports)/1000,4),'median_ms',median(ms),'max_ms',max(ms),'missing',[r['graph']for r in reports if not r[key]])
        print('retried',[(r['graph'],r[key+'_attempts'],round(r[key+'_ms'],2)) for r in reports if r[key+'_attempts']>1])
        print('routes',dict(Counter(r[key+'_branch']for r in reports if r[key])))
    print('intersection',sum(all(r[k]for k in names)for r in reports))
    print('union',sum(any(r[k]for k in names)for r in reports))
    with open(prefix+'.csv','w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(reports[0]));w.writeheader();w.writerows(reports)
if __name__=='__main__':verify(sys.argv[1],sys.argv[4:],int(sys.argv[2]),sys.argv[3])

