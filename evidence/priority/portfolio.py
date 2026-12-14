"""HCup reference run under Linux. Includes process startup and parsing. No solver answers as inputs."""
from prepare import *
import subprocess,time,tempfile,json
solver=Path(sys.argv[1]).resolve()
cfg=['-c','cutset','-p','prevent-subcycle','-s','inside']
print('binary',hashlib.sha256(solver.read_bytes()).hexdigest(),cfg,flush=True)
data=[z for z in cases(Path(sys.argv[2]))if z[0]in hard]
for i in (1,2,3):
 raw=(Path(sys.argv[2])/f'graph{i}.hcp').read_text()
 n=int(re.search(r'DIMENSION\s*:\s*(\d+)',raw)[1])
 L=[int(x)-1 for x in raw.split('EDGE_DATA_SECTION')[1].split('-1')[0].split()]
 v=list(range(n));data.insert(i-1,(i,n,list(zip(L[::2],L[1::2])),v,v,None))
from concurrent.futures import ThreadPoolExecutor
import threading
policies=['','-c cutset -p prevent-subcycle -s inside','-b merge-cutset -s outside','-b pair-cutset-balanced -s inside -c cutset-subcycle -p prevent-subcycle','-e sinz -b all-cutset -s inside -c subcycle -p prevent-subcycle']
print(policies,flush=True)
with tempfile.TemporaryDirectory() as tmp,open('portfolio.csv','w')as out,open('portfolio.jsonl','w')as logs:
 w=csv.writer(out);w.writerow(['graph','worker','budget_s','return','status','elapsed','input_sha256'])
 for i,n,es,p,inv,_ in data:
  f=Path(tmp)/f'graph{i}.hcp'
  body=''.join(f'{p[u]+1} {p[v]+1}\n'for u,v in es)
  f.write_text(f'NAME : graph{i}.hcp\nTYPE : HCP\nDIMENSION : {n}\nEDGE_DATA_FORMAT : EDGE_LIST\nEDGE_DATA_SECTION\n'+body+'-1\nEOF\n')

  barrier=threading.Barrier(len(policies))
  def worker(j):
   args=policies[j].split();barrier.wait()
   tic=time.monotonic()
   try:
    r=subprocess.run([str(solver),'-i',str(f)]+args,capture_output=True,timeout=10)
    dur=time.monotonic()-tic
    log=(r.stdout+r.stderr).decode(errors='replace')
    status='no_model';rc=r.returncode
    for l in log.splitlines():
     if not l.startswith('MODEL:'):continue
     a=[int(x)-1 for x in l[6:].split()]
     assert sorted(a)==list(range(n))
     q=[inv[x]for x in a];E={tuple(sorted(e)) for e in es}
     assert all(tuple(sorted(e))in E for e in zip(q,q[1:]+q[:1]))
     status='valid'
   except subprocess.TimeoutExpired as exc:
    dur=time.monotonic()-tic;status='timeout';rc='killed';log=((exc.stdout or b'')+(exc.stderr or b'')).decode(errors='replace')
   return j,rc,status,dur,log
  with ThreadPoolExecutor(max_workers=5)as ex: results=list(ex.map(worker,range(5)))
  print(i,[(j,status,round(dur,3))for j,rc,status,dur,log in results],flush=True)
  for j,rc,status,dur,log in results:
   if i<=3:assert status=='valid',log[:500]
   w.writerow([i,j,10,rc,status,dur,hashlib.sha256(f.read_bytes()).hexdigest()]);out.flush()
   print(json.dumps(dict(graph=i,worker=j,log=log)),file=logs,flush=True)
