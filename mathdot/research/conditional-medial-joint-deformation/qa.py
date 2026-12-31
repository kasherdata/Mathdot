"""Held-out bend profiles and strict nonadjacent triangle piercing witness.
No claim of exhaustive triangle contact detection; coplanar/tangent contacts omitted.
"""
import numpy as np,math,json
from scipy.spatial import cKDTree
import deform as d
base=d.anglefield
def make_angle(name):
 def field(s,w,a):
  t=np.clip((s+w)/(2*w),0,1);inside=(t>0)&(t<1)
  if name=='quintic':v=t**3*(10+t*(-15+6*t));dv=30*t*t*(1-t)**2
  elif name=='cosine':v=.5-.5*np.cos(np.pi*t);dv=.5*np.pi*np.sin(np.pi*t)
  else:
   q=t+.42*t*(1-t);v=q*q*(3-2*q);dv=6*q*(1-q)*(1+.42*(1-2*t))
  return a*v,np.where(inside,a*dv/(2*w),0)
 return field
def pierce(A,B):
 # Vectorized segment-triangle strict interior (Moller-Trumbore).
 e1=B[:,1]-B[:,0];e2=B[:,2]-B[:,0];hit=np.zeros(len(A),bool)
 for i in range(3):
  orig=A[:,i];D=A[:,(i+1)%3]-orig;h=np.cross(D,e2);det=np.einsum('ij,ij->i',e1,h);safe=np.abs(det)>1e-14
  inv=np.divide(1,det,out=np.zeros_like(det),where=safe);s=orig-B[:,0]
  u=inv*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1);v=inv*np.einsum('ij,ij->i',D,q);t=inv*np.einsum('ij,ij->i',e2,q)
  hit|=safe&(u>1e-7)&(v>1e-7)&(u+v<1-1e-7)&(t>1e-7)&(t<1-1e-7)
 return hit
def intersections(P):
 V,F=d.mesh(P);T=V[F];K=len(F)-2*P.shape[1]
 mn=T.min(1);mx=T.max(1);C=T.mean(1);rad=np.linalg.norm(T-C[:,None,:],axis=2).max(1)
 tree=cKDTree(C[:K]);pairs=tree.query_pairs(2*rad[:K].max()+1e-12,output_type='ndarray')
 # Cap against all side and other cap (small count), no need to use global large radius.
 tail=np.array([(i,j) for i in range(K,len(F)) for j in range(i)],dtype=np.int32)
 pairs=np.vstack([pairs,tail]);a,b=pairs.T
 keep=np.all(mx[a]>=mn[b]-1e-12,axis=1)&np.all(mx[b]>=mn[a]-1e-12,axis=1)
 a,b=a[keep],b[keep]
 keep=~np.any(F[a,:,None]==F[b,None,:],axis=(1,2));a,b=a[keep],b[keep]
 hit=pierce(T[a],T[b])|pierce(T[b],T[a]);return int(hit.sum()),len(a)
def main():
 # Explicit true crossing and separated non-contact controls.
 A=np.array([[[0,0,0],[1,0,0],[0,1,0]],[[0,0,0],[1,0,0],[0,1,0]]],float)
 B=np.array([[[.25,.25,-.5],[.25,.25,.5],[.35,.26,.5]],[[2,2,-.5],[2,2,.5],[2.1,2.1,.5]]])
 print('PIERCE controls',(pierce(A,B)|pierce(B,A)).tolist())
 for profile in ['cubic','quintic','cosine','skew']:
  d.anglefield=base if profile=='cubic' else make_angle(profile)
  for kind,angles in [('elbow',[30,60,90,105]),('shoulder',[25,50,75,90])]:
   s,_,P=d.rest(kind);w,_,_=d.config(kind)
   for adeg in angles:
    a=np.deg2rad(adeg);R,T,disc=d.reference(P,s,w,a)
    if R is None:print('HELDOUT REFUSE',profile,kind,adeg,disc);continue
    values=[]
    for m in ['lbs','dqs','average','hermite3','hermite5average','hermite5']:
     Q,ok,detail=d.pose(P,s,w,a,T,m)
     v=d.measures(P,Q,R,s,w);values.append([m,ok,round(v['rms_mm'],4),round(v['vol_pct'],5)])
    print('HELDOUT',profile,kind,adeg,'disc',round(disc,4),json.dumps(values))
 d.anglefield=base
 for kind,adeg in [('elbow',90),('shoulder',75)]:
  s,_,P=d.rest(kind,81,48);w,_,_=d.config(kind);a=np.deg2rad(adeg);R,T,disc=d.reference(P,s,w,a)
  for m in ['rest','reference','lbs','dqs','average','hermite3','hermite5']:
   if m=='rest':Q=P;ok=True
   elif m=='reference':Q=R;ok=True
   else:Q,ok,_=d.pose(P,s,w,a,T,m)
   print('TRIANGLE',kind,adeg,m,ok,intersections(Q),flush=True)
  for m in ['dqs','hermite5']:
   Q,ok,_=d.pose(P,s,w,a,T,m,.70*P[:,:,1].max())
   print('TRIANGLE OFFSET',kind,adeg,m,ok,intersections(Q),flush=True)
if __name__=='__main__':main()
