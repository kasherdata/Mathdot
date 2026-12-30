import numpy as np,json
from study import *
from controls import poses,posecert,blend,asset_guard
from minjerk import MinJerk
for k,ps in poses.items():
 P,N,F,S=mesh(k);r=float(np.linalg.norm(P[:,:2],axis=1).max())
 C=[MinJerk(Ref(k,*p))for p in ps]
 sr,tr,rr=np.meshgrid(np.linspace(.02,.98,13),np.arange(8)*np.pi/4,[0.,.5,.85],indexing='ij');Q=shape(k,sr,tr).reshape(-1,3);Q[:,:2]*=rr.ravel()[:,None]
 for j,(a,b)in enumerate(zip(C,C[1:])):
  if not guard([a],r)['pass_guard']or not guard([b],r)['pass_guard']:
   # Conservative fixed clip fallback: actual native DQ evaluator, no outside reference claimed.
   nat=Native(Ref(k,*ps[j+1]));p,m=native_eval(nat,P,'dqs_native');fallback=lambda X:native_eval(nat,X,'dqs_native')[0]
   f=fallback(P);assert np.array_equal(f,p)
   print(json.dumps(dict(kind=k,interval=j,pass_interval=False,exact_native_fallback=True)),flush=True);continue
  a0,b0,rad=posecert(a,b,r);mx=0;md=1e9;count=0
  if b0==0:
   for t in np.linspace(0,1,9):
    c=blend(a,b,t);J=jac(lambda X:correct(X,*c.data(X[:,2]+.5))[0],Q);det=np.linalg.det(J);mx=max(mx,float(abs(det-1).max()));md=min(md,float(det.min()));count+=len(Q)
  print(json.dumps(dict(kind=k,interval=j,pass_interval=b0==0,accepted_pose_cells=a0,refused_pose_cells=b0,rad_bound=rad,samples=count,det_maxerr=mx,det_min=md)),flush=True)
# Explicit globally self-contacting tube, local curvature budget satisfied.
class Loop:
 def __init__(self):
  s=BONES;a=2*np.pi*s;self.bC=np.stack([(1-np.cos(a))/(2*np.pi),np.zeros_like(s),np.sin(a)/(2*np.pi)],-1);n=np.stack([np.cos(a),np.zeros_like(a),-np.sin(a)],-1);d=np.stack([np.sin(a),np.zeros_like(a),np.cos(a)],-1);b=np.cross(d,n);self.bR=np.stack([n,b,d],-1)
ch=MinJerk(Loop());G=guard([ch],.012);P=np.array([[0,0,-.5],[0,0,.5]])
Q=correct(P,*ch.data(P[:,2]+.5))[0];sep=float(np.linalg.norm(Q[0]-Q[1]))
print(json.dumps(dict(kind='global_contact_negative',guard=G,rest_endpoint_distance=1.0,posed_endpoint_distance=sep,actual_coincident=sep<1e-12)),flush=True)

