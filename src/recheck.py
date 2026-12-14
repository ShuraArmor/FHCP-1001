"""Prepare an existing FHCP Challenge Set, or validate one run. Python 3, stdlib only."""
from pathlib import Path
from check_cycles import check
import sys,json,re,array,struct
root=Path(sys.argv[1])
if len(sys.argv)==2:
    with open('graphs.bin','wb')as out:
        for k in range(1,1002):
            text=(root/f'graph{k}.hcp').read_text()
            n=int(re.search(r'DIMENSION\s*:\s*(\d+)',text)[1])
            data=[int(x)-1 for x in text.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
            if len(data)%2 or min(data)<0 or max(data)>=n:raise ValueError(k)
            out.write(struct.pack('<ii',n,len(data)//2));out.write(struct.pack('<%di'%len(data),*data))
else:
    ids=set()
    with open('new_cycles.jsonl','w')as dst:
        for line in open(sys.argv[2]):
            k,branch,ms,w,d,count,imported,work,*vs=line.split()
            k=int(k)
            if k in ids or not 1<=k<=1001:raise ValueError(k)
            ids.add(k)
            if vs and 0<=float(ms)<=5000:
                dst.write(json.dumps(dict(graph=k,cycle=[int(x)+1 for x in vs]),separators=(',',':'))+'\n')
    print('graphs run:',len(ids))
    check(root,'new_cycles.jsonl')
