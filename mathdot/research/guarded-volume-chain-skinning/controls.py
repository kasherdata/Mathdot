import numpy as np,json
from study import mesh,shape,weights,Ref,Chain,guard,correct,ref_eval,Native,native_eval,cofactor_norm,jac,volume,error,ang
def blend(a,b,t):
 ch=object.__new__(Chain)
 for key in ['C','D','A','Q']:setattr(ch,key,getattr(a,key)*(1-t)+getattr(b,key)*t)
 return ch
def posecert(a,b,r,depth=0):
 g=guard([a,b],r,maxdepth=5)
 if g['pass_guard']:return 1,0,g['rad_bound']
 if depth==4:return 0,1,g['rad_bound']
 # If endpoints fail, do not claim whole interval safe; split only actual control-linear trajectory.
 c=blend(a,b,.5);p,q,x=posecert(a,c,r,depth+1);u,v,y=posecert(c,b,r,depth+1);return p+u,q+v,max(x,y)
def asset_guard(P,W,rest,explicit=True,scale=True):
 # Deliberately restrictive authoring contract: known straight rest chain and expected axial weights.
 z=P[:,2]+.5;expected=weights(z);okshape=W.shape==expected.shape
 return bool(explicit and scale and okshape and np.max(np.abs(rest-np.c_[np.zeros(7),np.zeros(7),np.linspace(-.5,.5,7)]))<1e-6 and np.all(z>=-1e-6) and np.all(z<=1+1e-6) and np.all(W>=0) and np.max(abs(W.sum(1)-1))<1e-4 and np.max(abs(W-expected))<1e-4)
def alt(ref,P,typ):
 C,R,K,L=ref.data(P[:,2]+.5);q=P[:,:2];k=np.linalg.norm(K,axis=1);a=K/np.maximum(k[:,None],1e-30);x=np.sum(q*a,1);v=q-a*x[:,None]
 if typ=='transverse':
  # Different exactly volume-preserving reference: keep bending coordinate, scale perpendicular coordinate by reciprocal Jacobian.
  q=a*x[:,None]+v/np.maximum(1-k*x,1e-20)[:,None]
 return C+np.einsum('nij,nj->ni',R[:,:,:2],q)
poses={'elbow':[(0,0),(.45,1.2),(.9,2.6),(1.35,4.5),(1.8,6.2),(2.6,7.5)],'shoulder':[(0,0),(.35,.6),(.7,1.4),(1.05,2),(1.45,3),(2.2,4)],'twist':[(0,0),(.45,1.2),(.9,2.6),(1.35,4.5),(1.8,6.2),(2.6,7.5)]}
if __name__=="__main__":
 for k,ps in poses.items():
  P,N,F,S=mesh(k);rad=float(np.linalg.norm(P[:,:2],axis=1).max());W=weights(S);rest=np.c_[np.zeros(7),np.zeros(7),np.linspace(-.5,.5,7)]
  tests={'valid':asset_guard(P,W,rest),'radial_weights':asset_guard(P,weights(np.clip(S+.1*P[:,0]/rad,0,1)),rest),'branch_extra':asset_guard(P,np.c_[W,np.zeros(len(W))],rest),'negative':asset_guard(P,W-np.eye(len(W),7)*.0001,rest),'off_axis':asset_guard(P,W,rest+np.array([.01,0,0])),'not_opt_in':asset_guard(P,W,rest,False),'nonrigid':asset_guard(P,W,rest,True,False)}
  # "negative" perturbation may reduce row sum; both invalid. Branch, radial, arbitrary rest and nonrigid explicitly refused.
  assert tests['valid'] and not any(v for n,v in tests.items()if n!='valid')
  print(json.dumps(dict(kind=k,asset_guard=tests)),flush=True)
  chains=[Chain(Ref(k,*p))for p in ps]
  for j,(a,b)in enumerate(zip(chains,chains[1:])):
   if not guard([a],rad)['pass_guard'] or not guard([b],rad)['pass_guard']:
    print(json.dumps(dict(kind=k,interval=j,endpoint_refuse=True,pass_guard=False)),flush=True);continue
   p,q,x=posecert(a,b,rad);maxdet=0;checks=0
   # Independent interior local coordinate probes (not only surface).
   sr,tr,rr=np.meshgrid(np.linspace(.02,.98,13),np.arange(8)*np.pi/4,[0.,.5,.85],indexing='ij');Q=shape(k,sr,tr).reshape(-1,3);Q[:,:2]*=rr.ravel()[:,None]
   if q==0:
    for t in np.linspace(0,1,9):
     ch=blend(a,b,t);fn=lambda X:correct(X,*ch.data(X[:,2]+.5))[0];J=jac(fn,Q);maxdet=max(maxdet,float(np.max(abs(np.linalg.det(J)-1))));checks+=len(Q)
   print(json.dumps(dict(kind=k,interval=j,pass_guard=q==0,accepted_pose_cells=p,refused_pose_cells=q,rad_bound=x,interior_samples=checks,jac_maxerr=maxdet)),flush=True)
  # Independent alternative authored deformation intents, substantial shape difference while preserving volume.
  for z in [2,3,4]:
   if z>=len(ps):continue
   ref=Ref(k,*ps[z]);ch=chains[z]
   if not guard([ch],rad)['pass_guard']:continue
   native=Native(ref);fn=lambda X:correct(X,*ch.data(X[:,2]+.5))[0];unc=lambda X:correct(X,*ch.data(X[:,2]+.5),warp=False)[0]
   for typ in ['transverse','constant_radius']:
    rfn=lambda X:alt(ref,X,typ);Q=rfn(P);J=jac(rfn,P);R=cofactor_norm(J,N)
    for lab,f in [('chain_volume',fn),('chain_uncorrected',unc),('dqs_ideal',lambda X:native_eval(native,X,'dqs_ideal')[0])]:
     X=f(P);ND=cofactor_norm(jac(f,P),N);d=error(X,Q)
     print(json.dumps(dict(kind=k,pose=z,alternative_ref=typ,method=lab,pos_rms=float(np.sqrt(np.mean(d*d))),normal_p95=float(np.quantile(ang(ND,R),.95)),ref_volume=float(volume(Q,F)/volume(P,F)),ref_jac_det_min=float(np.linalg.det(J).min()),ref_jac_det_max=float(np.linalg.det(J).max()))),flush=True)
 
