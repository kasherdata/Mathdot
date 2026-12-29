import json,math,random,time,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import numpy as np
from test import *
from plans import plan
def f32(x):return float(np.float32(x))
size=16
rng=np.random.default_rng(48177)
x,y=np.meshgrid(np.arange(size),np.arange(size))
tex=np.stack([np.ones_like(x),.5+.45*np.sin(x*.9+y*.3),((x//2+y//3)%2),rng.random(x.shape)],axis=-1)
# Both immutable textures explicitly linear, no SRGB.
tex8=np.round(tex*255).astype(np.uint8)
tex16=tex.astype(np.float16)
textures=[tex8.astype(float)/255,tex16.astype(float)]
cases=[
 ('ordinary',.8,(.01,.03),(.37,.19),'transmit'),
 ('grazing14',.1,(.02,.01),(.37,.19),'transmit'),
 ('grazing14_reflect',.1,(.02,.01),(.37,.19),'reflect'),
 ('thin105',.01,(.01,.02),(.37,.19),'transmit'),
 ('thin105_axial',.01,(.01,0.),(.37,.19),'reflect'),
 ('ultrathin722',.001,(.002,.004),(.37,.19),'transmit'),
 ('broad105',.01,(2.,0.),(.37,.19),'transmit'),
 ('negative_wrap',.01,(-.01,-.02),(.001,15.999),'reflect'),
 ('edge_signed',.01,(-.015,.025),(1.,0.),'transmit'),
 ('edge_positive',.1,(.0625,-.125),(15.99999,.00001),'transmit')
]
taps=[];descs=[];queries=[];timings=[]
positions=[(-17,-16),(-1,0),(0,0),(15,15),(16,0),(17,-1),(-16,16),(7,8),(8,7),(15,0),(0,15),(16,16)]
for k,(name,mu,h,base,kind) in enumerate(cases):
 W,Q,T,mt,R=params(mu,1.5,1e-5,kind);N=[truncation(t,q,1e-5) for t,q in zip(T,Q)]
 def direct_plan():return [(i,.5*sum(w*q**i for w,q,n in zip(W,Q,N) if i<n)) for i in range(max(N))]
 def grouped_plan():return plan(base,h,W,Q,N)
 tic=time.perf_counter_ns()
 for _ in range(20):d=direct_plan()
 td=(time.perf_counter_ns()-tic)/20
 tic=time.perf_counter_ns()
 for _ in range(20):g=grouped_plan()
 tg=(time.perf_counter_ns()-tic)/20
 def packed(p):return [[f32(base[0]+h[0]*i),f32(base[1]+h[1]*i),f32(w),0.] for i,w in p]
 dd,gg=packed(d),packed(g)
 a=len(taps);taps+=dd;b=len(taps);taps+=gg
 mass=.5*sum(w*(1-q**n)/(1-q) for w,q,n in zip(W,Q,N))
 tail=.5*sum(t*q**n for t,q,n in zip(T,Q,N))
 descs.append(dict(name=name,desc=[a,len(dd),b,len(gg)],mass=mass,tail=tail,budget=min(len(dd),len(gg))<=8))
 timings.append(dict(name=name,d=len(dd),g=len(gg),precompute_direct_us=td/1e3,precompute_group_us=tg/1e3))
 for px,py in positions:
  expected=[]
  for texture in textures:
   vals=[]
   for tt in [dd,gg]:
    r=np.zeros(4)
    for ox,oy,w,_ in tt:r+=w*sample(texture,(f32(px+ox),f32(py+oy)))
    vals.append(r.tolist())
   expected.append(vals)
  queries.append(dict(plan=k,xy=[px,py],expected=expected))
print('plans',len(descs),'queries',len(queries),'taps',len(taps))
print('ideal represented max grouped direct',max(abs(a-b) for q in queries for f in q['expected'] for a,b in zip(*f)))
for d in timings:print(d)
json.dump(dict(size=size,tex8=tex8.reshape(-1).tolist(),tex16=tex16.view(np.uint16).reshape(-1).tolist(),plans=descs,queries=queries,taps=taps),open('fixture.json','w'),separators=(',',':'))
