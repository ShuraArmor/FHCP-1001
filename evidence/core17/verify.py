"""Verify the reduced directed transition tables, not isomorphism of the original graphs."""
from pathlib import Path
import csv
def read(name):
    return [tuple(map(int,r.split())) for r in Path(name).read_text().splitlines()]
graphs={int(r['graph']):r for r in csv.DictReader(open('shapes.csv',encoding='utf-8-sig'))}
assert len(graphs)==17
group84=[868,944,965,966,974,976,983,993,998]
group140=[788,937,951,954,981,987,994]
assert set(group84+group140+[960])==set(graphs)
for i in group84:
    f=Path(f'canonical{i}_0.txt')
    assert len(read(f))==504
    assert f.read_bytes()==Path('canonical868_0.txt').read_bytes()
print('9 identical tables of 84 regions after canonicalization, including 8 folds')
a=read('raw788_0.txt')
for i in group140[1:]:
    d,*p=map(int,Path(f'map{i}.txt').read_text().split())
    assert d==0 and sorted(p)==list(range(840))
    b=read(f'raw{i}_0.txt')
    assert len(a)==len(b)==840
    assert all(len({p[k]//6 for k in range(j,j+6)})==1 for j in range(0,840,6))
    assert all(tuple(sorted(p[w] for w in a[j]))==b[p[j]] for j in range(840))
print('7 isomorphic tables of 140 regions, all region memberships and directed links preserved')
print('960',graphs[960])
refs=list(csv.DictReader(open('../mechanism/reference.csv')))
assert len([r for r in refs if int(r['graph']) in group84 and r['vessel_cuts']=='6'])==9
print('9 reference runs logged 6 targeted cut events each')
