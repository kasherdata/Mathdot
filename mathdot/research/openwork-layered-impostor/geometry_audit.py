"""Independent sampled authored parametric LOD discrepancy and mathematical projection-bound test."""
import math,json
import numpy as np
from pathlib import Path
from author import shape
import run as r
ROOT=Path(__file__).parent
def rings(t,ids,nv):
 result={}
 for k in np.unique(ids):
  q=t[ids==k];v=q[::2,0,:3];assert len(v)%nv==0
  result[int(k)]=v.reshape(-1,nv,3).astype(float)
 return result
def interp(a,u,v):
 U,V=a.shape[:2];u=u%1*U;v=v%1*V;i=np.floor(u).astype(int);j=np.floor(v).astype(int);s=u-i;t=v-j
 p00=a[i%U,j%V];p01=a[i%U,(j+1)%V];p10=a[(i+1)%U,j%V];p11=a[(i+1)%U,(j+1)%V]
 return np.where((t>=s)[...,None],(1-t)[...,None]*p00+(t-s)[...,None]*p01+s[...,None]*p11,(1-s)[...,None]*p00+(s-t)[...,None]*p10+t[...,None]*p11)
def main():
 t0,i0,m0=shape(0);t1,i1,m1=shape(1);t2,i2,m2=shape(2);lo=rings(t0,i0,6);mi=rings(t1,i1,10);fine=rings(t2,i2,16)
 rng=np.random.default_rng(211);errors={}
 for name,other in [('low',lo),('mid',mi)]:
  es=[];er=[];center=[]
  for k,a in fine.items():
   U,V=a.shape[:2];u,v=np.mgrid[:U,:V];u=u/U;v=v/V;z=interp(other[k],u,v);es.extend(np.linalg.norm(z-a,axis=-1).ravel())
   # Independent random parameter holdout between both represented triangle grids.
   n=1500;u=rng.random(n);v=rng.random(n);er.extend(np.linalg.norm(interp(other[k],u,v)-interp(a,u,v),axis=-1))
   b=other[k].mean(1);q=a.mean(1);u=np.arange(U)/U*len(b);i=np.floor(u).astype(int);x=u-i;center.extend(np.linalg.norm(q-b[i%len(b)]*(1-x[:,None])-b[(i+1)%len(b)]*x[:,None],axis=-1))
  errors[name]={'matched_vertex_samples':len(es),'max':float(np.max(es)),'RMS':float(np.sqrt(np.mean(np.array(es)**2))),'random_param_samples':len(er),'random_max':float(np.max(er)),'random_RMS':float(np.sqrt(np.mean(np.array(er)**2))),'centerline_max':float(np.max(center))}
 # Audit conservative bound over sample of actual surface vertices and random points inside sphere.
 dirs=[r.oct_decode(x,y) for y in np.linspace(-1,1,r.GRID) for x in np.linspace(-1,1,r.GRID)]
 a=t2[...,:3].reshape(-1,3);idx=rng.choice(len(a),15000,replace=False);p=a[idx].astype(float)
 q=r.norm(rng.normal(size=(15000,3)))*rng.random(15000)[:,None]**(1/3)*r.R;p=np.concatenate((p,q))
 states=json.loads((ROOT/'results/results.json').read_text())['sequence'];count=0;worst=0;ratio=0
 for a,e,d,la,le in states:
  V=r.direction(a,e);B=np.stack(r.frame(V));f=96/(2*np.tan(np.radians(r.FOV)/2))
  dest=f*(p@B.T)/(d-p@V)[:,None]
  for k,w in r.nodes(V):
   if w<=1e-8:continue
   C=np.stack(r.frame(dirs[k]));bound=f*(r.R*np.linalg.norm(B-C,2)/(d-r.R)+r.R*r.R/(d*(d-r.R)))
   src=f*(p@C.T)/d;err=np.linalg.norm(dest-src,axis=-1)
   count+=len(p);worst=max(worst,float(np.max(err-bound)));ratio=max(ratio,float(np.max(err)/bound));assert np.max(err)<=bound+1e-10
 result={'sampled_parametric_error':errors,'projection_audit':{'points':len(p),'source_point_comparisons':count,'observed_max_error_minus_bound':worst,'max_ratio':ratio,'proof_scope':'positions within fixed object sphere and centered planar chart, not visibility, silhouette or reflectance'}}
 (ROOT/'results/geometry-audit.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':main()
