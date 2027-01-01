"""Independently check sampled actual Godot frames, including swept clearance."""
import json,sys,numpy as np
def point(p,a,b):
 v=b-a;l=np.einsum("ij,ij->i",v,v);t=np.clip(np.einsum("ij,ij->i",p-a,v)/np.maximum(l,1e-18),0,1)
 return np.linalg.norm(p-(a+t[:,None]*v),axis=1)
with open(sys.argv[1]) as f:
 next(f);gap=1e6;sw=1e6;count=0;ss=0;phase_near=0;moving_near=0;states=np.zeros(8,dtype=int)
 for line in f:
  try:r=json.loads(line)
  except ValueError:continue
  a=np.array(r["snapshot"]).reshape(-1,12);n=len(a);i,j=np.triu_indices(n,1)
  x=a[i,:2];y=a[j,:2];p=a[i,10:12];q=a[j,10:12];radii=a[i,9]+a[j,9]
  dist=np.linalg.norm(x-y,axis=1);gap=min(gap,np.min(dist-radii))
  # Explicit intersection test plus endpoints to other segment.
  v=x-p;w=y-q
  cross=lambda a,b:a[:,0]*b[:,1]-a[:,1]*b[:,0]
  den=cross(v,w);nz=np.abs(den)>1e-12
  t=np.divide(cross(q-p,w),den,out=np.full_like(den,2),where=nz)
  u=np.divide(cross(q-p,v),den,out=np.full_like(den,2),where=nz)
  seg=np.minimum.reduce([point(p,q,y),point(x,q,y),point(q,p,x),point(y,p,x)])
  seg[(t>=0)&(t<=1)&(u>=0)&(u<=1)]=0
  sw=min(sw,np.min(seg-radii));count+=len(dist);ss+=1
  nearby=(dist<1.2)&(a[i,8]>.1)&(a[j,8]>.1)
  phase=np.abs((a[i,3]-a[j,3]+.5)%1-.5)
  phase_near+=np.count_nonzero(nearby&(phase<.015));moving_near+=np.count_nonzero(nearby)
  states+=np.bincount(a[:,7].astype(int),minlength=8)
 print("ACTUAL_SAMPLED snapshots",ss,"pairs",count,"min_gap_m",gap,"min_swept_gap_m",sw,"near_moving_pairs",moving_near,"phase_near",phase_near,"state_samples",states.tolist())
 if sw<.013:raise SystemExit(1)
