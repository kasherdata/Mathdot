"""Rotation-minimizing frames: ordinary projection, shortest arc, double reflection.
Synthetic analytic helix with sampled/noisy guides. No production/visual claim.
"""
import numpy as np, math, json
from pathlib import Path
EPS=1e-10

def unit(v):
 n=np.linalg.norm(v)
 return v/n if n>EPS else None

def project(r,t):return unit(r-np.dot(r,t)*t)
def shortest(r,t,u):
 # Rodrigues shortest rotation when not antipodal.
 c=float(np.dot(t,u));v=np.cross(t,u)
 if c<-.9999:return None
 return project(r+np.cross(v,r)+np.cross(v,np.cross(v,r))/(1+c),u)
def double(r,t,u,d):
 a=np.dot(d,d)
 if a<EPS**2 or np.dot(t,u)<-.9999:return None
 reflected_r=r-2*np.dot(r,d)/a*d;reflected_t=t-2*np.dot(t,d)/a*d
 q=u-reflected_t;b=np.dot(q,q)
 if b<EPS**2:return project(reflected_r,u)
 return project(reflected_r-2*np.dot(reflected_r,q)/b*q,u)
def tangents(p,mode):
 t=np.empty_like(p);t[1:-1]=p[2:]-p[:-2]
 t[0]=p[1]-p[0];t[-1]=p[-1]-p[-2]
 if mode=='endpoint2':t[0]=-3*p[0]+4*p[1]-p[2];t[-1]=3*p[-1]-4*p[-2]+p[-3]
 elif mode=='endpoint4':
  t[0]=(-25*p[0]+48*p[1]-36*p[2]+16*p[3]-3*p[4]);t[-1]=(25*p[-1]-48*p[-2]+36*p[-3]-16*p[-4]+3*p[-5])
  if len(p)>=5:t[2:-2]=-p[4:]+8*p[3:-1]-8*p[1:-3]+p[:-4]
 return np.stack([unit(x) if unit(x) is not None else np.array([np.nan]*3) for x in t])
def trace(p,r0,method,mode):
 t=tangents(p,mode)
 if not np.all(np.isfinite(t)):return None,0
 r=project(r0,t[0]);arr=[r];refused=0
 if r is None:return None,1
 for i in range(len(p)-1):
  if method=='project':n=project(r,t[i+1])
  elif method=='shortest':n=shortest(r,t[i],t[i+1])
  else:n=double(r,t[i],t[i+1],p[i+1]-p[i])
  if n is None:
   refused+=1;return None,refused
  r=n;arr.append(r)
 return np.stack(arr),refused

def helix(rise,turns,n,phase):
 q=np.linspace(0,T*turns,n)+phase;v=np.stack([np.cos(q),np.sin(q),rise*(q-phase)],axis=1)
 normal=np.stack([-np.cos(q),-np.sin(q),np.zeros(n)],axis=1)
 tangent=np.stack([-np.sin(q),np.cos(q),np.full(n,rise)],axis=1)/math.sqrt(1+rise**2)
 binormal=np.cross(tangent,normal);angle=-rise*(q-phase)/math.sqrt(1+rise**2)
 ref=np.cos(angle)[:,None]*normal+np.sin(angle)[:,None]*binormal
 return v,ref
T=2*math.pi;rng=np.random.default_rng(7732)
policies=[('project','ordinary'),('shortest','ordinary'),('double','ordinary'),('double','endpoint2'),('double','endpoint4')]
res={};n_cases=0
for noise in (0.,.001,.01,.035):
 errors={str(p):[] for p in policies};twists={str(p):[] for p in policies};refuses={str(p):0 for p in policies}
 for rise in (.1,.3,.7,1.5):
  for turns in (1,2):
   for n in (14,27,53):
    last={}
    for frame in range(20):
     phase=frame*.035;base,ref=helix(rise,turns,n,phase)
     step=np.mean(np.linalg.norm(np.diff(base,axis=0),axis=1));p=base+rng.normal(0,noise*step,base.shape)
     # Start side authored along exact root normal, projected onto actual sampled tangent.
     for method,mode in policies:
      key=str((method,mode));r,fail=trace(p,ref[0],method,mode);refuses[key]+=fail
      if r is None:continue
      angles=np.degrees(np.arccos(np.clip(np.sum(r*ref,axis=1),-1,1)))
      errors[key].extend(angles.tolist())
      # Remove known analytic frame motion by comparing residual twist vectors.
      delta=r-ref
      if key in last:twists[key].extend(np.linalg.norm(delta-last[key],axis=1).tolist())
      last[key]=delta
     n_cases+=1
 out={}
 for key in errors:
  a=np.array(errors[key]);j=np.array(twists[key]);out[key]={'angle_rms_deg':float(np.sqrt(np.mean(a*a))),'angle_p95_deg':float(np.quantile(a,.95)),'angle_max_deg':float(a.max()),'residual_frame_delta_rms':float(np.sqrt(np.mean(j*j))),'refused_guides':refuses[key]}
 res[str(noise)]=out
# Deliberately invalid cusp and repeated point: exact tangent zero should refuse.
invalids=[np.array([[0.,0,0],[1,0,0],[0,0,0],[-1,0,0],[-2,0,0]]),np.array([[0.,0,0],[0,0,0],[1,0,0],[2,0,0],[3,0,0]])]
print(json.dumps({'cases':n_cases,'noise_relative_to_mean_segment':res,'degenerate_refusals':[trace(p,np.array([0.,1.,0.]),'double','endpoint2')[0] is None for p in invalids]},indent=2));Path(__file__).with_name('results.json').write_text(json.dumps({'cases':n_cases,'noise_relative_to_mean_segment':res,'degenerate_refusals':[trace(p,np.array([0.,1.,0.]),'double','endpoint2')[0] is None for p in invalids]},indent=2))
