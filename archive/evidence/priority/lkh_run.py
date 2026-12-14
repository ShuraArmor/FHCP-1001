from prepare import *
import subprocess,time,tempfile,json
from concurrent.futures import ThreadPoolExecutor
if not __debug__:raise RuntimeError('assertions required')
solver=Path(sys.argv[1]).resolve()
print('binary',hashlib.sha256(solver.read_bytes()).hexdigest(),flush=True)
H={int(r['graph']):r for r in csv.DictReader(open('hcup_run.csv'))}
data=[z for z in cases(Path(sys.argv[2]))if z[0]in hard]
for i in (1,2,3):
 raw=(Path(sys.argv[2])/f'graph{i}.hcp').read_text()
 n=int(re.search(r'DIMENSION\s*:\s*(\d+)',raw)[1])
 L=[int(x)-1 for x in raw.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
 v=list(range(n));data.insert(i-1,(i,n,list(zip(L[::2],L[1::2])),v,v,None))
with open('lkh_run.csv','w',newline='')as out,open('lkh_logs.jsonl','w') as logs:
 w=csv.writer(out);w.writerow(['graph','seed','budget_s','status','elapsed_process','input_sha256'])
 for i,n,es,p,inv,_ in data:
  body=''.join(f'{p[u]+1} {p[v]+1}\n'for u,v in es)
  raw=f'NAME : graph{i}.hcp\nTYPE : HCP\nDIMENSION : {n}\nEDGE_DATA_FORMAT : EDGE_LIST\nEDGE_DATA_SECTION\n'+body+'-1\nEOF\n'
  h=hashlib.sha256(raw.encode()).hexdigest()
  assert h==H[i]['input_sha256']
  def worker(seed):
   with tempfile.TemporaryDirectory()as tmp:
    folder=Path(tmp)
    (folder/'g.hcp').write_bytes(raw.encode())
    (folder/'trial.par').write_text(f'PROBLEM_FILE = g.hcp\nSEED = {seed}\nRUNS = 1000\nOPTIMUM = 0\nSTOP_AT_OPTIMUM = YES\nTRACE_LEVEL = 0\nTOTAL_TIME_LIMIT = 5\n')
    start=time.monotonic()
    try:
     r=subprocess.run([str(solver),'trial.par'],cwd=folder,timeout=5,capture_output=True,text=True)
     elapsed=time.monotonic()-start
     log=r.stderr
     m=re.search(r'FIRST_MS=([\d.]+)\s+CYCLE (.*)',log)
     if m:
      a=list(map(int,m[2].split()));assert sorted(a)==list(range(n))
      q=[inv[x]for x in a];E={tuple(sorted(e)) for e in es}
      assert all(tuple(sorted(e))in E for e in zip(q,q[1:]+q[:1]))
      status='valid' if elapsed<=5 else 'late'
     else:
      assert r.returncode==0 and 'LKH_MS='in log,(r.stdout[:300],log[:200])
      status='no_model'
    except subprocess.TimeoutExpired as exc:
     elapsed=time.monotonic()-start;status='timeout';log=(exc.stderr or b'').decode(errors='replace')
    return seed,status,elapsed,log
  with ThreadPoolExecutor(max_workers=3)as ex: results=list(ex.map(worker,[71,179,509]))
  print(i,[(j,status,round(dur,3))for j,status,dur,log in results],flush=True)
  for j,status,dur,log in results:
   if i<=3:assert status=='valid',log[:500]
   w.writerow([i,j,5,status,dur,h]);out.flush()
   print(json.dumps(dict(graph=i,seed=j,log=log)),file=logs,flush=True)
