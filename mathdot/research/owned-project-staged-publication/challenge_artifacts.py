"""Disposable POSIX concurrent spool/publish challenge; no native artifacts."""
import subprocess,sys,tempfile,json,time
from pathlib import Path
from p0_artifact_gate import Publisher,verify
from test_p0_artifact_gate import fixture
worker="""import json,sys,time,pathlib
from p0_artifact_gate import Publisher,verify,Refusal
cfg=json.loads(pathlib.Path(sys.argv[1]).read_text()); p=Publisher(sys.argv[2],'room')
v=verify(sys.argv[3],*cfg);pathlib.Path(sys.argv[5]).write_text('ready')
gate=pathlib.Path(sys.argv[6]);deadline=time.monotonic()+5
while not gate.exists():
 if time.monotonic()>deadline:raise RuntimeError('gate timeout')
 time.sleep(.005)
try:print(json.dumps({'ok':True,'receipt':p.publish(sys.argv[4],0,v)},sort_keys=True))
except Refusal as e:print(json.dumps({'ok':False,'reason':str(e)},sort_keys=True))
finally:p.close()
"""
def paired(duplicate):
 with tempfile.TemporaryDirectory(prefix='p0-atomic-challenge-') as d:
  p=Path(d); pub=Publisher(p/'pub','room');pub.close()
  a=fixture(p/'a','Group');b=a if duplicate else fixture(p/'b','Other')
  children=[];gate=p/'go'
  for i,(cfg,stage,op) in enumerate([(a,'a','one'),(b,'a' if duplicate else 'b','one' if duplicate else 'two')]):
   cfg_path=p/f'cfg{i}.json';cfg_path.write_text(json.dumps(cfg))
   children.append(subprocess.Popen([sys.executable,'-c',worker,str(cfg_path),str(p/'pub'),str(p/stage),op,str(p/f'ready{i}'),str(gate)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
  deadline=time.monotonic()+5
  while not all((p/f'ready{i}').exists() for i in range(2)):
   if time.monotonic()>deadline:
    for c in children:c.kill();c.wait()
    raise RuntimeError('ready timeout')
   time.sleep(.005)
  gate.write_text('go')
  rows=[]
  for c in children:
   out,err=c.communicate(timeout=10);assert c.returncode==0 and not err,(c.returncode,err);rows.append(json.loads(out))
  pub=Publisher(p/'pub','room');assert pub.active()['revision']==1;pub.close()
  if duplicate: assert all(r['ok'] for r in rows) and rows[0]['receipt']==rows[1]['receipt'],rows
  else: assert sum(r['ok'] for r in rows)==1 and any(r.get('reason')=='stale_base' for r in rows),rows
if __name__=="__main__":
 for i in range(8):paired(False);paired(True)
 print('ARTIFACT_CONCURRENCY_PASS distinct=8 exact_duplicate=8')
