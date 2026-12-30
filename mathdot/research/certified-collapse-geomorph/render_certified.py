import numpy as np,struct,json,subprocess,os
from guard import read,clean
from generate import unit
from pathlib import Path
times=[0,.12,.28,.45,.51,.48,.53,.47,.55,.70,.86,1,.91,.73,.52,.48,.34,.17,0,0]
def save(path,P,A,F):
 P=np.asarray(P,np.float32);A=np.asarray(A,np.float32);F=np.asarray(F,np.uint32)
 open(path,'wb').write(struct.pack('<II',len(P),F.size)+P.tobytes()+A.tobytes()+F.tobytes())
def ease(x):return x*x*(3-2*x)
def stage(P,A,F,maps,weights,t):
 # Continuous position and interpolated attributes, smoothstep each stage; length weights cap linear path speed.
 if t>=1:
  for m in maps:F=clean(P,m[F])
  return P,A,F
 weights=np.maximum(np.array(weights,float),1e-20);bounds=np.r_[0,np.cumsum(weights)/weights.sum()]
 z=min(len(maps)-1,np.searchsorted(bounds,t,side='right')-1);u=(t-bounds[z])/(bounds[z+1]-bounds[z])
 for m in maps[:z]:F=clean(P,m[F])
 m=maps[z];u=ease(u);return P+(P[m]-P)*u,A+(A[m]-A)*u,F
def certified(P,A,F,maps,cutoffs,t):
 if t>=1:
  for m in maps:F=clean(P,m[F])
  return P,A,F
 z=min(len(maps)-1,int(t*len(maps)));u=t*len(maps)-z;s=np.float32(ease(u))
 for m in maps[:z]:F=clean(P,m[F])
 m=maps[z]
 if s>=cutoffs[z]:return P,A,clean(P,m[F])
 if s<=.5:return P+(P[m]-P)*s,A+(A[m]-A)*s,F
 q=np.float32(1)-s;return P[m]+(P-P[m])*q,A[m]+(A-A[m])*q,F
def run(k,tier):
 P,A,F,C,T,maps,e=read(k,tier);q=np.load(f'{k}.{tier}.trajectory.npz');total=q['globalmap'];length=q['length'];w=np.load(f'{k}.{tier}.waves.npz');wm=w['maps'];wl=w['length']
 n=np.load(f'{k}.{tier}.nearest_vertex.npz');p=np.load(f'{k}.{tier}.nearest_point.npz')
 d=Path(f'{k}.{tier}.certframes');d.mkdir(exist_ok=True);fine=d/'fine.bin';coarse=d/'coarse.bin';save(fine,P,A,F);save(coarse,P,A,T);frames=[]
 for i,t in enumerate(times):
  a=.32+.055*i;dist=1.52+.75*t;eye=np.array([dist*np.cos(a),dist*np.sin(a),.15+.13*np.sin(.31*i)]);D=unit(-eye);X=unit(np.cross(D,[0,0,1]));Y=np.cross(X,D);B=np.stack([X,Y,D],1)
  fn=d/f'{i}.txt';frames.append(str(fn));morphs={}
  cutoffs=[x['cutoff']for x in next(v for v in map(json.loads,open('numeric_guard.jsonl'))if v['kind']==k and v['tier']==tier)['rows']]
  morphs['waves_certified']=certified(P,A,F,wm,cutoffs,t)
  morphs['waves_uniform']=stage(P,A,F,wm,np.ones(len(wm)),t)
  with open(fn,'w')as f:
   f.write(str(t)+' '+' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n');f.write(f'fine {fine}\ncoarse {coarse}\n')
   for lab,(pp,aa,ff)in morphs.items():
    path=d/f'{i}.{lab}.bin';save(path,pp,aa,ff);f.write(f'{lab} {path}\n')
 with open(f'{k}.{tier}.cert_raster.log','w')as f:subprocess.run(['./raster',*frames],stdout=f,check=True)
if __name__=='__main__':
 for k in ['carved','torus','lobes','seam']:
  for t in ['h2','h3']:run(k,t)

