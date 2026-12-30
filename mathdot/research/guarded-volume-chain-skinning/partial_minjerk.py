import numpy as np,json
from study import mesh,Ref,Chain,guard,ref_eval,correct,jac,cofactor_norm,error,ang,volume
from controls import alt
from minjerk import MinJerk
def partial(ch,P,gamma):
 C,R,K,L=ch.data(P[:,2]+.5);q=P[:,:2]*L[:,None]**(-gamma/2);k=np.linalg.norm(K,axis=1);a=K/np.maximum(k[:,None],1e-30);x=np.sum(a*q,1);rad=1-2*gamma*k*x;y=2*x/(1+np.sqrt(np.maximum(rad,1e-20)));q=q+a*(y-x)[:,None]
 J=L**(1-gamma)*(1-k*y)/(1-gamma*k*y)
 return C+np.einsum('nij,nj->ni',R[:,:,:2],q),J
for k,amp,tw in [('elbow',1.35,4.5),('shoulder',1.45,3),('twist',2.6,7.5)]:
 P,N,F,S=mesh(k);r=Ref(k,amp,tw);ch=MinJerk(r);rad=np.max(np.linalg.norm(P[:,:2],axis=-1));G=guard([ch],rad);# uniform over gamma bound: allow radius multiplier max(1,1/sqrt(lo)).
 # Use upper speed bound on each segment from convex derivative hull, multiply maximum to cover all gamma.
 upper=max(np.linalg.norm(x,axis=1).max()for x in ch.D);radall=G['rad_bound']*max(1,np.sqrt(upper))
 print(json.dumps(dict(kind=k,partial_guard=bool(G['pass_guard']and radall<.92),worst_partial_rad_bound=float(radall),speed_upper=float(upper))),flush=True)
 for label,rf in [('normal_axis_volume',lambda X:ref_eval(r,X)),('transverse_volume',lambda X:alt(r,X,'transverse')),('constant_radius',lambda X:alt(r,X,'constant_radius'))]:
  R=rf(P);RN=cofactor_norm(jac(rf,P),N)
  for gamma in [0,.25,.5,.75,1]:
   f=lambda X:partial(ch,X,gamma)[0];Q,Jref=partial(ch,P,gamma);J=jac(f,P);d=error(Q,R);n=cofactor_norm(J,N)
   print(json.dumps(dict(kind=k,reference=label,gamma=gamma,pos_rms=float(np.sqrt(np.mean(d*d))),normal_p95=float(np.quantile(ang(n,RN),.95)),det_min=float(np.linalg.det(J).min()),det_formula_error=float(np.max(abs(np.linalg.det(J)-Jref))),volume_ratio=volume(Q,F)/volume(P,F))),flush=True)

