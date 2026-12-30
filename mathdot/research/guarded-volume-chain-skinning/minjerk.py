import numpy as np,json,math
from study import *
from controls import poses,posecert
from septic import restnorm
def bezier(p,d,a,h):
 return np.stack([p[:-1],p[:-1]+h*d[:-1]/5,p[:-1]+2*h*d[:-1]/5+h*h*a[:-1]/20,p[1:]-2*h*d[1:]/5+h*h*a[1:]/20,p[1:]-h*d[1:]/5,p[1:]],1)
class MinJerk(Chain):
 def __init__(self,ref):
  super().__init__(ref);oldC=self.C.copy();p=ref.bC;d=ref.bR[:,:,2];h=BONES[1]-BONES[0]
  def jerk(C):return 60*np.diff(C,n=3,axis=1)/h**3
  base=jerk(bezier(p,d,np.zeros_like(p),h));A=[]
  for i in range(N_BONE):
   a=np.zeros((N_BONE,3));a[i,0]=1
   A.append(jerk(bezier(np.zeros_like(p),np.zeros_like(d),a,h))[:,:,0])
  A=np.stack(A,-1) # segment x quadratic Bernstein index x knot acceleration variables.
  G=np.array([[math.comb(2,i)*math.comb(2,j)/(5*math.comb(4,i+j))for j in range(3)]for i in range(3)])
  H=h*np.einsum('sik,ij,sjl->kl',A,G,A);B=h*np.einsum('sik,ij,sjd->kd',A,G,base)
  ac=np.linalg.solve(H,-B);self.C=bezier(p,d,ac,h);self.D=5*np.diff(self.C,axis=1)/h;self.A=4*np.diff(self.D,axis=1)/h
  J=jerk(self.C);J0=jerk(oldC)
  self.condition=float(np.linalg.cond(H));self.knot_jerk=float(np.max(np.linalg.norm(J[:-1,-1]-J[1:,0],axis=1)));self.end_jerk=float(max(np.linalg.norm(J[0,0]),np.linalg.norm(J[-1,-1])))
  self.jerk_energy=float(h*np.einsum('sid,ij,sjd',J,G,J));self.simple_jerk_energy=float(h*np.einsum('sid,ij,sjd',J0,G,J0))
  assert self.knot_jerk<1e-8 and self.end_jerk<1e-8 and self.jerk_energy<=self.simple_jerk_energy+1e-8
if __name__=='__main__':
 for k,ps in poses.items():
  P,N,F,S=mesh(k);rad=np.max(np.linalg.norm(P[:,:2],axis=-1));prev=None
  for z,(a,b)in enumerate(ps):
   ref=Ref(k,a,b);ch=MinJerk(ref);G=guard([ch],rad)
   row=dict(kind=k,pose=z,guard=G,knot_jerk=ch.knot_jerk,end_jerk=ch.end_jerk,jerk_energy=ch.jerk_energy,simple_energy=ch.simple_jerk_energy,solve_condition=ch.condition)
   if prev is not None and guard([prev],rad)['pass_guard'] and G['pass_guard']:
    p,q,b0=posecert(prev,ch,rad);row.update(pose_interval_pass=q==0,interval_accepted_cells=p,interval_refused_cells=q)
   prev=ch
   if not G['pass_guard']:print(json.dumps(row),flush=True);continue
   f=lambda X:correct(X,*ch.data(X[:,2]+.5))[0];rq=ref_eval(ref,P);rn=cofactor_norm(jac(lambda X:ref_eval(ref,X),P),N)
   ss,tt=np.meshgrid(BONES[1:-1],np.arange(48)*2*np.pi/48,indexing='ij');ss=ss.ravel();tt=tt.ravel();eps=1e-6;pa=shape(k,ss-eps,tt);pb=shape(k,ss+eps,tt)
   na=cofactor_norm(jac(f,pa,h=eps/10),restnorm(k,ss-eps,tt));nb=cofactor_norm(jac(f,pb,h=eps/10),restnorm(k,ss+eps,tt));jump=ang(na,nb)
   p,n,o=report(P,N,F,rq,rn,f);row.update(knot_normal_jump_max=float(jump.max()),knot_normal_jump_p95=float(np.quantile(jump,.95)),**o);print(json.dumps(row),flush=True);np.savez(f'{k}.{z}.minjerk.npz',P=p,N=n,F=F)

