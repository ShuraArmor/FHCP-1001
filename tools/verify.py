"""Verify all saved runs with Python only. Does not build or call a solver."""
from tours import unpack
import csv, hashlib, json, random, re, statistics, struct, subprocess, sys, tempfile, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('graphs', type=Path)
parser.add_argument('--archive', type=Path, help='also verify frozen sources in an external snapshot')
args = parser.parse_args()
GRAPH_DIR = args.graphs.resolve()
ARCHIVE = args.archive.resolve() if args.archive else None
if not __debug__:
    raise SystemExit('Use Python without -O.')

def load_graph(i):
    text = (GRAPH_DIR / f'graph{i}.hcp').read_text()
    n = int(re.search(r'DIMENSION\s*:\s*(\d+)', text)[1])
    raw = text.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()
    a = [int(x) - 1 for x in raw]
    assert len(a) % 2 == 0 and 0 <= min(a) <= max(a) < n
    return n, list(zip(a[::2], a[1::2]))

def validate(n, edges, q):
    assert len(q) == n and set(q) == set(range(n)), 'missing or repeated vertices'
    assert all(min(u,v)*n + max(u,v) in edges for u,v in zip(q,q[1:]+q[:1])), 'missing edge'

def archive(logs):
    data = ROOT/'results'
    names = ['complete1', 'complete_perm']
    rng = random.Random(20261213)
    hashes = [hashlib.sha256(), hashlib.sha256()]
    times = [[], []]
    with (logs/'results/complete1.txt').open() as a, (logs/'results/complete_perm.txt').open() as b, (data/'all_runs.csv').open() as f:
        rows = csv.DictReader(f)
        for i in range(1,1002):
            r = next(rows)
            n, es = load_graph(i)
            assert (int(r['graph']),int(r['n']),int(r['edges'])) == (i,n,len(es))
            E = {min(x,y)*n+max(x,y) for x,y in es}
            labels = list(range(n))
            rng.shuffle(labels)
            permuted = es.copy()
            rng.shuffle(permuted)
            inv = [0]*n
            for u,v in enumerate(labels):
                inv[v] = u
            for j,(log,edges) in enumerate(((a,es),(b,permuted))):
                key = names[j]
                values = [labels[x] if j else x for pair in edges for x in pair]
                hashes[j].update(struct.pack('<%di'%(2+len(values)),n,len(edges),*values))
                num, branch, ms, tries, _, _, _, _, *path = next(log).split()
                assert int(num)==i and r[key+'_branch']==branch and int(tries)==int(r[key+'_attempts'])
                assert abs(float(ms)-float(r[key+'_ms']))<0.000501 and 0<=float(ms)<=15000 and r[key]=='1'
                q = list(map(int,path))
                assert len(q)==n and min(q)>=0 and max(q)<n
                validate(n,E,[inv[v] for v in q] if j else q)
                times[j].append(float(ms))
        assert next(rows,None) is None and not a.read() and not b.read()
    expected = [s.split()[0] for s in (data/'input_hash.txt').read_text().splitlines() if s.strip()]
    assert [d.hexdigest() for d in hashes]==expected, 'unexpected graph ordering'
    for name,t in zip(names,times):
        print(name,len(t),'valid cycles, sum (s)',round(sum(t)/1000,5),'median (ms)',statistics.median(t),'maximum (ms)',max(t), flush=True)

def gpu(logs):
    base = ROOT/'experiments'/'gpu'
    ids = {int(r['graph']) for r in csv.DictReader((ROOT/'evidence/StructHCP-table5-17.csv').open())}
    graphs = {}
    for i in ids:
        n, es = load_graph(i)
        graphs[i] = n, {min(x,y)*n+max(x,y) for x,y in es}
    for name,modes,subset,reps in [('repeat',[0,3,4,5,6],[960],24),('all',[0,5],ids,1),('crosscheck',[5],ids,1)]:
        expected = {(i,j,m) for i in subset for j in range(reps) for m in modes}
        elapsed = {m:[] for m in modes}
        with (logs/'experiments/gpu'/(name+'.txt')).open() as f, (base/(name+'.csv')).open() as data:
            for row in csv.DictReader(data):
                i,j,m,*q = map(int,next(f).split())
                assert (i,j,m)==tuple(int(row[x]) for x in ['id','rep','mode'])
                expected.remove((i,j,m))
                validate(*graphs[i],q)
                elapsed[m].append(float(row['ms']))
            assert not expected and not f.read()
        print(name,'all valid, median ms by mode', {m:round(statistics.median(v),3) for m,v in elapsed.items()})

def experiments(logs):
    # Run the archived analysis in a scratch directory. No raw graphs are distributed.
    with tempfile.TemporaryDirectory() as root:
        dest=Path(root)/'evidence'
        shutil.copytree(ROOT/'evidence',dest)
        p=dest/'priority'
        shutil.copyfile(logs/'evidence/priority/paired.txt', p/'paired.txt')
        sys.path.insert(0,str(p))
        from prepare import cases
        with (p/'pair.bin').open('wb') as g:
            for _,n,es,perm,_,_ in cases(GRAPH_DIR):
                g.write(struct.pack('<%di'%(2+2*len(es)),n,len(es),*(perm[x] for edge in es for x in edge)))
        for script in ['verify_pair','verify_hcup','verify_external','verify_certificate']:
            command = [sys.executable, script+'.py', str(GRAPH_DIR)]
            if ARCHIVE and script == 'verify_pair':
                command.append(str(ARCHIVE))
            subprocess.run(command, cwd=p, check=True)
        subprocess.run([sys.executable,'verify.py'],cwd=dest/'core17',check=True)
        assert (dest/'all_runs.csv').read_bytes()==(ROOT/'results/all_runs.csv').read_bytes()
        assert list(csv.DictReader((p/'paired_verified.csv').open()))==list(csv.DictReader((ROOT/'evidence/priority/paired_verified.csv').open()))

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        logs = Path(temp)
        print('Restoring six witness logs from the supplied graphs...', flush=True)
        unpack(GRAPH_DIR, logs)
        print('All six SHA-256 digests match.', flush=True)
        archive(logs)
        gpu(logs)
        experiments(logs)
