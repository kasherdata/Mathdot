import numpy as np,json
from scipy.spatial.transform import Rotation
from study import *
from controls import poses
class Chain3(Chain):
 def __init__(self,ref):
  super().__init__(ref);p=ref.bC;d=ref.bR[:,:,2];a=np.gradient(d,BONES,axis=0,edge_order=2);a-=d*np.sum(a*d,axis=1,keepdims=True);j=np.gradient(a,BONES,axis=0,edge_order=2);h=BONES[1]-BONES[0]
  self.C=np.stack([p[:-1],p[:-1]+h*d[:-1]/7,p[:-1]+2*h*d[:-1]/7+h*h*a[:-1]/42,p[:-1]+3*h*d[:-1]/7+3*h*h*a[:-1]/42+h**3*j[:-1]/210,p[1:]-3*h*d[1:]/7+3*h*h*a[1:]/42-h**3*j[1:]/210,p[1:]-2*h*d[1:]/7+h*h*a[1:]/42,p[1:]-h*d[1:]/7,p[1:]],1)
  self.D=7*np.diff(self.C,axis=1)/h;self.A=6*np.diff(self.D,axis=1)/h
 def data(self,s):
  h=BONES[1]-BONES[0];j=np.clip(np.floor(s/h).astype(int),0,N_BONE-2);u=s/h-j
  C=np.einsum('ni,nij->nj',basis(u,7),self.C[j]);d=np.einsum('ni,nij->nj',basis(u,6),self.D[j]);dd=np.einsum('ni,nij->nj',basis(u,5),self.A[j]);lam=np.linalg.norm(d,axis=-1);z=unit(d)
  q=unit(np.einsum('ni,nij->nj',basis(u,3),self.Q[j]));R=Rotation.from_quat(q).as_matrix();v=R[:,:,2];k=np.cross(v,z);c=np.sum(v*z,axis=-1)
  def align(a):return a+np.cross(k,a)+np.cross(k,np.cross(k,a))/np.maximum(1+c[:,None],1e-20)
  x=align(R[:,:,0]);y=align(R[:,:,1]);R=np.stack([x,y,z],-1);dp=(dd-z*np.sum(dd*z,axis=1,keepdims=True))/np.maximum(lam[:,None]**2,1e-30);K=np.stack([np.sum(dp*x,1),np.sum(dp*y,1)],-1)
  return C,R,K,lam
def restnorm(k,s,t,h=1e-5):
 return unit(np.cross((shape(k,s,t+h)-shape(k,s,t-h))/(2*h),(shape(k,s+h,t)-shape(k,s-h,t))/(2*h)))
if __name__=="__main__":
 for k,ps in poses.items():
  P,N,F,S=mesh(k);rad=np.max(np.linalg.norm(P[:,:2],axis=-1))
  for z,(a,b)in enumerate(ps):
   ref=Ref(k,a,b);c2=Chain(ref);c3=Chain3(ref);g2=guard([c2],rad);g3=guard([c3],rad)
   if not g2['pass_guard']:continue
   rq=ref_eval(ref,P);rn=cofactor_norm(jac(lambda X:ref_eval(ref,X),P),N)
   ss,tt=np.meshgrid(BONES[1:-1],np.arange(48)*2*np.pi/48,indexing='ij');ss=ss.ravel();tt=tt.ravel();eps=1e-6
   pa=shape(k,ss-eps,tt);pb=shape(k,ss+eps,tt);na=restnorm(k,ss-eps,tt);nb=restnorm(k,ss+eps,tt)
   for label,ch,g in [('C2',c2,g2),('C3',c3,g3)]:
    if not g['pass_guard']:
     print(json.dumps(dict(kind=k,pose=z,method=label,guard=g)),flush=True);continue
    f=lambda X:correct(X,*ch.data(X[:,2]+.5))[0];a0=cofactor_norm(jac(f,pa,h=eps/10),na);b0=cofactor_norm(jac(f,pb,h=eps/10),nb);jump=ang(a0,b0)
    q,n,o=report(P,N,F,rq,rn,f);print(json.dumps(dict(kind=k,pose=z,method=label,guard=g,knot_normal_jump_max=float(jump.max()),knot_normal_jump_p95=float(np.quantile(jump,.95)),**o)),flush=True)
    if label=='C3':np.savez(f'{k}.{z}.septic.npz',P=q,N=n,F=F)
 
