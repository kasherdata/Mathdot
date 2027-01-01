from pathlib import Path
import struct,json,math,statistics,hashlib,sys
p=Path(sys.argv[1]);refs=Path(sys.argv[2])
truth=struct.unpack('<32768d',(refs/'reference-centered64.bin').read_bytes());old=struct.unpack('<256d',(refs/'reference-extra-top64.bin').read_bytes())+truth[:-256]
raw={k:struct.unpack('<32768e',(refs/(k+'.bin')).read_bytes()) for k in ['baseline','clamp_old','centered','clamp','stable','stable8192']}
def inv(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def model(A,B,f0):return (1+f0*(1/B-1))*((1-f0)*A+f0*B)
def load(tag):
 f=p/(tag+'.log');b=f.read_bytes();s=b.decode('utf-16') if b.startswith((b'\xff\xfe',b'\xfe\xff')) else b.decode('utf-8-sig');j=json.loads([x for x in s.splitlines() if x.startswith('DFG_MAT=')][-1][8:]);return j,s
def hash(tag):return hashlib.sha256((p/tag/'matrix.png').read_bytes()).hexdigest()

out={}
for mode in ['metal','dielectric','white','toon','unlit']:
 tags=['pre-off-safe-'+mode,'pre-on-safe-'+mode]
 a,alog=load(tags[0]);b,blog=load(tags[1])
 q=[abs(round(x*255)-round(y*255)) for u,v in zip(a['records'],b['records']) for x,y in zip(u['rgb'],v['rgb'])]
 row={'hash_equal':hash(tags[0])==hash(tags[1]),'old_safe_parity':hash(tags[0])==hash('safe-on-'+mode),'max_delta_code':max(q),'changed_channels':sum(x>0 for x in q),'diag':[line for s in [alog,blog] for line in s.splitlines() if 'ERROR' in line or 'WARNING' in line]}
 if mode in ['metal','dielectric']:
  row['old_raw_parity']=hash('pre-off-raw-'+mode)==hash('safe-off-'+mode)
  row['on_raw_safe_parity']=hash('pre-on-raw-'+mode)==hash(tags[1])
  white,_=load('pre-off-safe-white')
  f0s=[.2,.5,.8] if mode=='metal' else [.04]*3
  errors=[]
  for aa,bb,w in zip(a['records'],b['records'],white['records']):
   i=(aa['y']*128+aa['x'])*2; A,B=truth[i:i+2];scale=inv(w['rgb'][0])
   for k,(x,y) in enumerate(zip(aa['rgb'],bb['rgb'])):
    t=scale*model(A,B,f0s[k]);errors.append((abs(inv(x)-t),abs(inv(y)-t),aa['x'],aa['y'],k))
  row['mean_before']=statistics.mean(t[0] for t in errors);row['mean_after']=statistics.mean(t[1] for t in errors)
  row['max_before']=max(t[0] for t in errors);row['max_after']=max(t[1] for t in errors)
  row['better']=sum(t[1]<t[0]-1e-12 for t in errors);row['equal']=sum(abs(t[1]-t[0])<=1e-12 for t in errors);row['worse']=sum(t[1]>t[0]+1e-12 for t in errors)
  row['worst_regressions']=sorted(errors,key=lambda t:t[1]-t[0],reverse=True)[:5]
 out[mode]=row
print(json.dumps(out))
