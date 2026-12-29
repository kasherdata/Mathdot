import numpy as np,json
from pathlib import Path
rng=np.random.default_rng(0x713ebfa2)
rows=[]
for family in range(6):
 for seed in range(3):
  L=2.0 if family==5 else 1.0
  if family==0:t=np.linspace(0,L,31)
  elif family==1:t=np.r_[0,np.sort(rng.uniform(.01,.99,23)),1]
  elif family==2:t=np.array([0,.23,.3978,.4001,.4013,.4027,.4071,.61,1])
  elif family==3:t=np.linspace(0,L,41)
  elif family==4:t=np.r_[0,np.sort(rng.uniform(.01,.99,24)),1]
  else:t=np.linspace(0,L,321)
  p=float(rng.uniform(0,6.28))
  xyz=np.stack([.12*np.sin(2*np.pi*t+p),.05*np.cos(3*np.pi*t+p),.03*np.sin(5*np.pi*t)],1)
  sc=np.stack([1+.1*np.sin(3*np.pi*t+p),1+.05*np.cos(2*np.pi*t),1+.08*np.sin(4*np.pi*t+p)],1)
  bs=.4+.3*np.sin(3*np.pi*t+p)
  if family==2:
   xyz[:]=0;sc[:]=1;bs[:]=0
   xyz[3]=[.035,.01,-.015];xyz[4]=[.08,.02,-.04];xyz[5]=[-.025,0,.01]
   sc[3]=[1.02,1.01,1];sc[4]=[1.1,.9,1.05];sc[5]=[.98,1,1]
   bs[3:6]=[.3,.95,.15]
  if family==3:xyz*=1000 # position range >100m, value quantization floor matters
  if family==4:
   xyz=t[:,None]*np.array([.2,-.08,.06])+np.array([.1,.07,.03])
   sc=1+t[:,None]*np.array([.04,-.03,.02]);bs=.1+.6*t
  rows.append({'name':f'f{family}_{seed}','family':family,'length':L,'times':t.tolist(),'position':xyz.tolist(),'scale':sc.tolist(),'blend':bs.tolist(),'mode':'linear'})
# Explicit refused modes, demonstrated with actual native original codec.
t=[0,.25,.5,.75,1.]
xyz=[[0,0,0],[.15,.02,0],[-.04,.08,0],[.12,-.02,0],[0,0,0]]
sc=[[1,1,1],[1.15,1,.9],[.9,1.15,1],[1.13,.91,1],[1,1,1]]
bs=[0,.9,.2,.7,0]
for mode in ['nearest','cubic','ease','loop','blend_range']:
 r={'name':mode,'family':6,'length':1.,'times':t,'position':xyz,'scale':sc,'blend':bs,'mode':mode}
 if mode=='blend_range':r['blend']=[0,9,-10,12,0]
 rows.append(r)
Path('fixture.json').write_text(json.dumps({'rows':rows},separators=(',',':')))
