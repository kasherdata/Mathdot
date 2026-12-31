"""Explicit future device matrix on owner's chosen native executable. Default dry run, no device access unless --execute."""
from pathlib import Path
import argparse,subprocess,json,sys
ROOT=Path(__file__).parent
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--engine',required=True)
 p.add_argument('--backend',choices=['vulkan','d3d12'],required=True)
 p.add_argument('--out',required=True)
 p.add_argument('--frames',type=int,default=120)
 p.add_argument('--count',type=int,choices=[1,36,64],default=1)
 p.add_argument('--full',action='store_true')
 p.add_argument('--execute',action='store_true')
 opt=p.parse_args();dest=Path(opt.out).resolve()
 tiers=['fine','mid','low','qem_low','auto'] if not opt.full else ['fine','mid','low','qem_mid','qem_low','official_nearest_mid','official_nearest_low','auto']
 jobs=[]
 for attr in ([1,0] if opt.full else [1]):
  for shadow in ([1,0] if opt.full else [1]):
   for tier in tiers:
    if not attr and tier.startswith('official_'):continue # compressed-only forced compact official levels
    for phase in ('timing','beauty','mask'):
     if phase=='mask' and shadow==0:continue
     out=dest/f'{tier}_a{attr}_s{shadow}_{phase}'
     cmd=[opt.engine,'--path',str(ROOT/'fixture'),'--rendering-method','forward_plus','--rendering-driver',opt.backend,'--script','device.gd','--','--mode=render',f'--tier={tier}',f'--count={opt.count}',f'--attr={attr}',f'--shadow={shadow}',f'--frames={opt.frames}',f'--capture={int(phase!="timing")}',f'--mask={int(phase=="mask")}',f'--out={out}']
     jobs.append({'tier':tier,'attr':attr,'shadow':shadow,'phase':phase,'out':str(out),'cmd':cmd})
 if not opt.execute:
  print(json.dumps(jobs,indent=2));return
 dest.mkdir(parents=True,exist_ok=True)
 receipts=[]
 for j in jobs:
  out=Path(j['out']);out.mkdir(parents=True,exist_ok=True)
  with (out/'engine.log').open('w',encoding='utf8') as f:rc=subprocess.run(j['cmd'],stdout=f,stderr=subprocess.STDOUT,timeout=180).returncode
  data=json.loads((out/'timing.json').read_text()) if (out/'timing.json').exists() else {}
  receipt={k:j[k] for k in ('tier','attr','shadow','phase')};receipt['returncode']=rc;receipt['driver']=data.get('driver');receipt['fails']=data.get('failures');receipts.append(receipt)
  (dest/'receipts.json').write_text(json.dumps(receipts,indent=2))
  if rc!=0 or not data or data['failures'] or data.get('driver')!=opt.backend:
   raise SystemExit('Stop; unexpected backend or failed device test: '+str(receipt))
if __name__=='__main__':main()
