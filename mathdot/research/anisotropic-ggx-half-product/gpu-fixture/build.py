import math,random,json,sys
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
# standalone fixture source includes known formulas; no actual renderer run.
f16=lambda x:float(np.float16(x))
cap=65504.;rows=[]
def make(name,r,a,F,e,H,V,L,factors,acc,diagnostic=False):
 a0=[r,a,F,e]+list(H)+[0]+list(V)+[0]+list(L)+[0]+list(factors)+[acc,0,0,0]
 v=list(map(f16,a0))
 r,a,F,e=v[:4];H=np.array(v[4:7]);V=np.array(v[8:11]);L=np.array(v[12:15]);light,atten,coat,spec=v[16:20];acc=v[20]
 status=0;wanted=-1.;wide=-1.
 if 0<r<=1 and abs(a)<=1 and L[2]>0 and V[2]>0 and np.dot(H,H)>.5:
  alpha=r*r;aspect=math.sqrt(1-a*.9);ax,ay=alpha/aspect,alpha*aspect
  D=1/(math.pi*ax*ay*((H[0]/ax)**2+(H[1]/ay)**2+H[2]**2)**2)
  NV=max(V[2],f16(.0001));NL=L[2]
  G=.5/(NL*math.sqrt((ax*V[0])**2+(ay*V[1])**2+NV**2)+NV*math.sqrt((ax*L[0])**2+(ay*L[1])**2+NL*NL))
  wide=acc+e*NL*D*F*G*light*atten*coat*spec
  if wide>cap or not math.isfinite(wide):status=3
  elif r>=.125:status=2
  else:status=1;wanted=f16(wide)
 # strict rows exclude subnormal external inputs, independent of internal arithmetic underflow (source diagnostic).
 has_sub=any(0<abs(x)<2**-14 for x in v)
 if has_sub and not diagnostic:return
 if not diagnostic and status==1 and (wide<2**-14 or abs(wide-cap)<16):return
 rows.append(dict(input=v,family=name,status=status,wanted=wanted,wide=wide,diagnostic=diagnostic))
for r in [.001,.005,.01,.02,.03,.05,.1,.124,.125,.2,.5,1]:
 for a in [-.95,0,.95]:
  for F in [.04,.8]:
   # physically valid aligned mirror, vary light factor to create representable and above-range controls.
   for atten in [.0005,.1,1]:
    make('aligned',r,a,F,1,[0,0,1],[0,0,1],[0,0,1],[1,atten,1,1],.2)
rng=np.random.default_rng(8471)
for j in range(160):
 r=float(10**rng.uniform(-2.7,0));a=float(rng.uniform(-1,1))
 theta=math.atan(r*r*10**rng.uniform(-1,1));phi=float(rng.uniform(0,2*math.pi))
 H=np.array([math.sin(theta)*math.cos(phi),math.sin(theta)*math.sin(phi),math.cos(theta)])
 T=np.array([math.cos(theta)*math.cos(phi),math.cos(theta)*math.sin(phi),-math.sin(theta)])
 B=np.cross(H,T);ang=float(rng.uniform(0,2*math.pi));T=T*math.cos(ang)+B*math.sin(ang)
 k=float(rng.uniform(0,1.35));V=H*math.cos(k)+T*math.sin(k);L=H*math.cos(k)-T*math.sin(k)
 if min(V[2],L[2])<=0:continue
 # Freeze represented post-H values, not assume device normalize implementation.
 V=np.array(list(map(f16,V)));L=np.array(list(map(f16,L)));H=np.array(V+L,dtype=np.float16).astype(float);H/=np.linalg.norm(H)
 make('oriented',r,a,.04 if j%2 else .8,1.2,H,V,L,[.8,10**rng.uniform(-3,0),.9,.8],1.1)
for r in [2**-24,2**-20,2**-15,2**-14,.001,.02]:
 for x in [0,2**-24,2**-15]:
  make('ftz_telemetry',r,.95,.04,1,[x,0,1],[x,0,1],[x,0,1],[1,.1,1,1],.1,True)
for r,a,H,V,L in [(0,0,[0,0,1],[0,0,1],[0,0,1]),(.02,1.5,[0,0,1],[0,0,1],[0,0,1]),(.02,0,[0,0,0],[0,0,1],[0,0,1]),(.02,0,[0,0,1],[0,0,-1],[0,0,1])]:
 make('invalid',r,a,.04,1,H,V,L,[1,.1,1,1],.1)
from collections import Counter
print('rows',len(rows),'strict',Counter(x['status'] for x in rows if not x['diagnostic']),'diag',Counter(x['status'] for x in rows if x['diagnostic']))
json.dump({'rows':rows},open('fixture.json','w'),separators=(',',':'))
