#!/usr/bin/env python3
'''Independent float64 static finite-cylinder/tetrahedron diagnostic.
Clipped slab polytope projected into the plane perpendicular to axis.
This is not exact predicates, continuous collision, or engine force code.
'''
import numpy as np
import math,itertools,json,collections
from scipy.optimize import minimize
EPS=np.finfo(float).eps; I=np.eye(4); ED=list(itertools.combinations(range(4),2))
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
def clip_witness(v,c,a,H,r):
 v=np.asarray(v,float);p=v-np.asarray(c,float);a=np.asarray(a,float)
 if not np.isfinite(p).all() or not np.isfinite(a).all() or not np.isfinite([H,r]).all() or np.linalg.norm(a)==0 or H<=0 or r<=0:raise ValueError('invalid cylinder/tet parameters')
 a=a/np.linalg.norm(a)
 scale=max(1.,np.max(np.linalg.norm(p,axis=1)),H,r);tol=64*EPS*scale
 if abs(np.linalg.det((p[1:]-p[0]).T))<=256*EPS*scale**3:return dict(status='degenerate',w=None)
 z=p@a;overlap=min(float(z.max()),H)-max(float(z.min()),-H)
 if overlap<0:return dict(status='clear' if overlap < -tol else 'uncertain_axial',raw='clear',w=None,overlap=overlap,tol=tol)
 e=np.eye(3)[np.argmin(abs(a))];u=np.cross(a,e);u/=np.linalg.norm(u);b=np.cross(a,u)
 B=[]
 for i in range(4):
  if -H<=z[i]<=H:B.append(I[i])
 for i,j in ED:
  dz=z[j]-z[i]
  if dz==0:continue
  for q in (-H,H):
   t=(q-z[i])/dz
   if 0<=t<=1:B.append((1-t)*I[i]+t*I[j])
 if not B:return dict(status='uncertain_axial',raw='clear',w=None,overlap=overlap,tol=tol)
 B=np.array(B);project=(B@p)@np.column_stack([u,b]);ds=np.sum(project*project,axis=1);k=int(np.argmin(ds));best=ds[k];w=B[k].copy();feature='vertex'
 for i,j in itertools.combinations(range(len(B)),2):
  D=project[j]-project[i];den=D@D
  if den==0:continue
  t=np.clip(-project[i]@D/den,0.,1.);q=project[i]+t*D;d=q@q
  if d<best:best=d;w=(1-t)*B[i]+t*B[j];feature='segment'
 if best>0:
  for i,j,k in itertools.combinations(range(len(B)),3):
   x=project[i];d=project[j]-x;e=project[k]-x;den=cross2(d,e)
   if abs(den)<=64*EPS*max(1.,np.linalg.norm(d)*np.linalg.norm(e)):continue
   y=cross2(-x,e)/den;t=cross2(d,-x)/den;s=1-y-t
   if min(s,y,t)>=-32*EPS:
    alpha=np.maximum([s,y,t],0);alpha/=alpha.sum();q=alpha@project[[i,j,k]];dist=q@q
    if dist<best:best=dist;w=alpha@B[[i,j,k]];feature='triangle'
    if best<=tol*tol:break
 d=math.sqrt(max(0.,best));raw='clear' if d>r else ('tangent' if d==r or overlap==0 else 'interior')
 status='clear' if d>r+tol else ('interior' if overlap>tol and d<r-tol else 'uncertain_boundary')
 return dict(status=status,raw=raw,d=d,w=w,overlap=overlap,tol=tol,feature=feature,nclip=len(B),z=z)

def qp(v,c,a,H):
 p=np.asarray(v)-np.asarray(c);a=np.asarray(a).copy();a/=np.linalg.norm(a);z=p@a
 if z.min()>H or z.max()<-H:return None
 q=p-z[:,None]*a;G=q@q.T
 i=int(z.argmin());j=int(z.argmax());targ=np.clip(0,max(-H,z[i]),min(H,z[j]));w=np.zeros(4)
 if z[j]==z[i]:w[i]=1
 else:t=(targ-z[i])/(z[j]-z[i]);w[i]=1-t;w[j]=t
 con=[{'type':'eq','fun':lambda w:w.sum()-1,'jac':lambda w:np.ones(4)},{'type':'ineq','fun':lambda w:H-z@w,'jac':lambda w:-z},{'type':'ineq','fun':lambda w:H+z@w,'jac':lambda w:z}]
 res=minimize(lambda w:.5*np.dot(w@q,w@q),w,jac=lambda w:G@w,method='SLSQP',bounds=[(0,1)]*4,constraints=con,options={'ftol':1e-13,'maxiter':300})
 feas=min(res.x.min(),H-abs(z@res.x),1-abs(res.x.sum()-1))>=-1e-8 and abs(res.x.sum()-1)<=1e-8
 return res.success and feas,float(np.linalg.norm(res.x@q)),res.x,res.message

def main():
 rng=np.random.default_rng(20270101);counts=collections.Counter();feat=collections.Counter();maxd=maxd2=maxb=maxa=maxrad=0.;samples=[]
 for _ in range(2500):
  v=rng.uniform(-1.5,1.5,(4,3))+rng.uniform(-1.2,1.2,3);c=rng.uniform(-.5,.5,3);a=rng.normal(size=3);a/=np.linalg.norm(a);H=rng.uniform(.08,1.3);r=rng.uniform(.1,1.2);out=clip_witness(v,c,a,H,r);truth=qp(v,c,a,H);counts[out['status']]+=1
  if truth is None:
   counts['axially_disjoint']+=1;assert out['w'] is None;continue
  ok,d,w,msg=truth;counts['qp_success' if ok else 'qp_fail']+=1
  if not ok or out['w'] is None:counts['distance_or_class_mismatch']+=1;continue
  e=abs(d-out['d']);maxd=max(maxd,e);maxd2=max(maxd2,abs(d*d-out['d']**2));feat[out['feature']]+=1
  if e>2e-6 or (d<r-2e-6 and out['status']!='interior') or (d>r+2e-6 and out['status']!='clear'):counts['distance_or_class_mismatch']+=1
  bw=out['w'];pos=bw@(v-c);zz=pos@a;maxb=max(maxb,abs(bw.sum()-1),max(0.,-bw.min()));maxa=max(maxa,max(0.,abs(zz)-H));maxrad=max(maxrad,abs(np.linalg.norm(pos-zz*a)-out['d']));samples.append((v,c,a,H,r,out))
 # Independent rigid transformations, axial sign reversal and cap boundary control.
 rng2=np.random.default_rng(20270102);rigidd=0.;rigidmiss=0
 for v,c,a,H,r,out in samples[:300]:
  M=rng2.normal(size=(3,3));Q,_=np.linalg.qr(M);shift=rng2.uniform(-100,100,3);b=clip_witness(v@Q.T+shift,c@Q.T+shift,-a@Q.T,H,r);rigidmiss+=int(b['status']!=out['status']);rigidd=max(rigidd,abs(b['d']-out['d']))
 # Tet sits above cylinder cap, first vertex touches exactly at axial end.
 v=np.array([[0.,0.,1.],[.2,0.,1.1],[0.,.2,1.1],[0.,0.,1.2]])
 cap=clip_witness(v,np.zeros(3),[0,0,1],1,.5)
 assert cap['status']=='uncertain_boundary' and cap['raw']=='tangent'
 counts.setdefault('qp_fail',0);counts.setdefault('distance_or_class_mismatch',0)
 out={'seed':20270101,'ordinary_tets':2500,**counts,'max_abs_distance_error':maxd,'max_abs_squared_distance_error':maxd2,'witness_features':dict(feat),'witness_bary_error':maxb,'witness_axial_excess':maxa,'witness_radial_consistency':maxrad,'rigid_reverse_cases':300,'rigid_reverse_class_diff':rigidmiss,'rigid_reverse_max_distance_error':rigidd,'cap_tangent_status':cap['status'],'scope':'float64 numerical static witness only, not certified clearance or CCD'}
 assert not counts['distance_or_class_mismatch'] and not rigidmiss;print(json.dumps(out,indent=2))
if __name__=='__main__':main()
