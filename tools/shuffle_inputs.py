"""Recreate the vertex and edge ordering for the external robustness test."""
import random,struct,array,hashlib,sys
from pathlib import Path
rng=random.Random(20261213)
raw=Path(sys.argv[1])
out=Path(sys.argv[2])
assert raw.resolve()!=out.resolve()
with raw.open('rb')as f,out.open('wb')as b:
    for i in range(1001):
        h=f.read(8);n,m=struct.unpack('<ii',h)
        q=array.array('i');q.fromfile(f,2*m)
        edges=list(zip(q[::2],q[1::2]))
        p=list(range(n));rng.shuffle(p);rng.shuffle(edges)
        b.write(h);array.array('i',[p[x]for e in edges for x in e]).tofile(b)
    assert not f.read(1)
print(hashlib.sha256(raw.read_bytes()).hexdigest(),'original')
print(hashlib.sha256(out.read_bytes()).hexdigest(),'permuted')
