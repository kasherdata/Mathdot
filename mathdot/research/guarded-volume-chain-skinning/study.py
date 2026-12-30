import numpy as np,math,json
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
from scipy.integrate import cumulative_simpson
N_BONE=7
BONES=np.linspace(0,1,N_BONE)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def weights(s,kind='regular'):
 s=np.asarray(s);r=s*(N_BONE-1);W=np.zeros((*r.shape,N_BONE))
 for i in range(-1,N_BONE+1):
  x=abs(r-i);a=np.where(x<1,2/3-x*x+.5*x**3,np.where(x<2,(2-x)**3/6,0));W[...,min(N_BONE-1,max(0,i))]+=a
 return W/np.maximum(W.sum(-1,keepdims=True),1e-30)
def shape(k,s,t):
 if k=='elbow':r=.058+.024*np.sin(np.pi*s)**2;rx=r*(1+.09*np.sin(5*np.pi*s));ry=r*.82
 elif k=='shoulder':r=.055+.065*np.exp(-((s-.41)/.29)**2);rx=r*1.12;ry=r*.89
 else:r=.063+.012*np.sin(2*np.pi*s+.5);rx=r;ry=r*.91
 detail=1+.025*np.sin(14*t+18*s)*np.sin(np.pi*s)**2+.018*np.cos(11*np.pi*s+3*t)
 return np.stack([rx*detail*np.cos(t),ry*detail*np.sin(t),s-.5],-1)
def mesh(k,ns=41,nt=48):
 s,t=np.meshgrid(np.linspace(0,1,ns),np.arange(nt)*2*np.pi/nt,indexing='ij');P=shape(k,s,t).reshape(-1,3);F=[]
 for i in range(ns-1):
  for j in range(nt):
   a=i*nt+j;b=i*nt+(j+1)%nt;c=(i+1)*nt+(j+1)%nt;d=(i+1)*nt+j
   F.extend([[a,b,c],[a,c,d]])
 # winding conventional cross(b-a,c-a) points outward in xy
 for z in [0,1]:
  c=len(P);P=np.vstack([P,[0,0,z-.5]])
  for j in range(nt):
   a=j if not z else (ns-1)*nt+j;b=(j+1)%nt if not z else (ns-1)*nt+(j+1)%nt
   F.append([c,b,a]if z==0 else[c,a,b])
 F=np.array(F,int);s0=np.r_[s.ravel(),0,1]
 # true rest parametric normals on side; cap centers axial, shared rim smooth baseline separately indicated.
 h=1e-5;ds=(shape(k,s+h,t)-shape(k,s-h,t))/(2*h);dt=(shape(k,s,t+h)-shape(k,s,t-h))/(2*h);N=unit(np.cross(dt,ds)).reshape(-1,3);N=np.vstack([N,[0,0,-1],[0,0,1]])
 return P,N,F,s0
def geomnormal(P,F):
 X=P[F];A=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]);N=np.zeros_like(P)
 for i in range(3):np.add.at(N,F[:,i],A)
 return unit(N)
def volume(P,F):X=P[F];return float(np.sum(X[:,0]*np.cross(X[:,1],X[:,2]))/6)
def angles(k,s,amp,tw):
 if k=='elbow':
  width=.14;a=amp*.5*(np.tanh((s-.5)/width)-np.tanh(-.5/width));da=amp*.5/width/np.cosh((s-.5)/width)**2;b=.12*amp*np.sin(np.pi*s);db=.12*amp*np.pi*np.cos(np.pi*s)
 elif k=='shoulder':
  width=.23;a=amp*.5*(np.tanh((s-.42)/width)-np.tanh(-.42/width));da=amp*.5/width/np.cosh((s-.42)/width)**2;b=.35*amp*np.sin(np.pi*s);db=.35*amp*np.pi*np.cos(np.pi*s)
 else:
  a=.28*amp*np.sin(np.pi*s);da=.28*amp*np.pi*np.cos(np.pi*s);b=.18*amp*np.sin(2*np.pi*s);db=.36*amp*np.pi*np.cos(2*np.pi*s)
 theta=tw*(.7*s+.3*s*s*(3-2*s))
 return a,b,da,db,theta
def frame(k,s,amp,tw):
 a,b,da,db,th=angles(k,np.asarray(s),amp,tw)
 d=np.stack([np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)],-1);n=np.stack([np.cos(a),np.zeros_like(a),-np.sin(a)],-1);v=np.cross(d,n)
 x=n*np.cos(th)[...,None]+v*np.sin(th)[...,None];y=-n*np.sin(th)[...,None]+v*np.cos(th)[...,None]
 dp=n*(da*np.cos(b))[...,None]+v*db[...,None];kap=np.stack([(dp*x).sum(-1),(dp*y).sum(-1)],-1)
 return np.stack([x,y,d],-1),kap
class Ref:
 def __init__(self,k,amp,tw,res=8193):
  self.k=k;self.amp=amp;self.tw=tw;s=np.linspace(0,1,res);R,K=frame(k,s,amp,tw);C=cumulative_simpson(R[:,:,2],x=s,axis=0,initial=0)+[0,0,-.5];self.C=CubicSpline(s,C,axis=0);self.bR,self.bK=frame(k,BONES,amp,tw);self.bC=self.C(BONES)
 def data(self,s):
  R,K=frame(self.k,s,self.amp,self.tw);return self.C(s),R,K,np.ones_like(s)
def correct(P,C,R,K,lam,warp=True):
 s=P[:,2]+.5;q=P[:,:2]/np.sqrt(lam)[:,None]if warp else P[:,:2]
 k=np.linalg.norm(K,axis=1);a=K/np.maximum(k[:,None],1e-30);x=np.sum(q*a,1);rad=1-2*k*x
 if warp:
  y=2*x/(1+np.sqrt(np.maximum(rad,1e-20)));q=q+(y-x)[:,None]*a
 return C+np.einsum('nij,nj->ni',R[:,:,:2],q),rad
def ref_eval(ref,P):return correct(P,*ref.data(P[:,2]+.5))[0]
def basis(t,n):return np.stack([math.comb(n,i)*t**i*(1-t)**(n-i)for i in range(n+1)],-1)
def qmul(a,b):return np.concatenate([a[...,:3]*b[...,3:4]+b[...,:3]*a[...,3:4]+np.cross(a[...,:3],b[...,:3]),a[...,3:4]*b[...,3:4]-np.sum(a[...,:3]*b[...,:3],-1,keepdims=True)],-1)
def qcon(q):return q*np.array([-1,-1,-1,1])
class Chain:
 def __init__(self,ref):
  p=ref.bC;R=ref.bR;d=R[:,:,2];a=np.gradient(d,BONES,axis=0,edge_order=2);a-=d*np.sum(a*d,axis=1,keepdims=True);h=BONES[1]-BONES[0]
  self.C=np.stack([p[:-1],p[:-1]+h*d[:-1]/5,p[:-1]+2*h*d[:-1]/5+h*h*a[:-1]/20,p[1:]-2*h*d[1:]/5+h*h*a[1:]/20,p[1:]-h*d[1:]/5,p[1:]],1)
  q=Rotation.from_matrix(R).as_quat()
  for j in range(1,len(q)):
   if q[j]@q[j-1]<0:q[j]*=-1
  qd=np.gradient(q,BONES,axis=0,edge_order=2);self.Q=np.stack([q[:-1],q[:-1]+h*qd[:-1]/3,q[1:]-h*qd[1:]/3,q[1:]],1)
  self.D=5*np.diff(self.C,axis=1)/h;self.A=4*np.diff(self.D,axis=1)/h
 def data(self,s):
  h=BONES[1]-BONES[0];j=np.clip(np.floor(s/h).astype(int),0,N_BONE-2);u=s/h-j
  C=np.einsum('ni,nij->nj',basis(u,5),self.C[j]);d=np.einsum('ni,nij->nj',basis(u,4),self.D[j]);dd=np.einsum('ni,nij->nj',basis(u,3),self.A[j]);lam=np.linalg.norm(d,axis=-1);z=unit(d)
  q=unit(np.einsum('ni,nij->nj',basis(u,3),self.Q[j]));R=Rotation.from_quat(q).as_matrix();v=R[:,:,2];k=np.cross(v,z);c=np.sum(v*z,axis=-1)
  def align(a):return a+np.cross(k,a)+np.cross(k,np.cross(k,a))/np.maximum(1+c[:,None],1e-20)
  x=align(R[:,:,0]);y=align(R[:,:,1]);R=np.stack([x,y,z],-1);dp=(dd-z*np.sum(dd*z,axis=1,keepdims=True))/np.maximum(lam[:,None]**2,1e-30);K=np.stack([np.sum(dp*x,1),np.sum(dp*y,1)],-1)
  return C,R,K,lam
def split(B):
 a=B.copy();left=[a[0]];right=[a[-1]]
 while len(a)>1:a=(a[:-1]+a[1:])*.5;left.append(a[0]);right.append(a[-1])
 return np.array(left),np.array(right[::-1])
def guard(chains,radius,maxdepth=8):
 # Each input is one endpoint control table. Convex hull over endpoints certifies their linear control interpolation too.
 stack=[([c.D[i]for c in chains],[c.A[i]for c in chains],[c.Q[i]for c in chains],0)for i in range(N_BONE-1)]
 worst=0.;min_speed=1e9;maxangle=0.;bad=0;cells=0
 while stack:
  DD,AA,QQ,dep=stack.pop();D=np.concatenate(DD);A=np.concatenate(AA);Q=np.concatenate(QQ);q=unit(Q.mean(0));axis=Rotation.from_quat(q).as_matrix()[:,2];d=D@axis;lo=float(d.min())
  qproj=Q@q;ql=float(qproj.min());qt=np.linalg.norm(Q-qproj[:,None]*q,axis=1).max();dt=np.linalg.norm(D-d[:,None]*axis,axis=1).max()
  ang=2*np.arctan2(qt,ql)+np.arctan2(dt,lo) if lo>0 and ql>0 else np.pi
  cur=float(np.linalg.norm(A,axis=1).max()/max(lo,1e-20)**2);rad=2*cur*radius/np.sqrt(max(lo,1e-20))
  ok=lo>.55 and ql>.3 and ang<1.3 and rad<.92
  if not ok and dep<maxdepth:
   Ds=[split(a)for a in DD];As=[split(a)for a in AA];Qs=[split(a)for a in QQ]
   for i in [0,1]:stack.append(([x[i]for x in Ds],[x[i]for x in As],[x[i]for x in Qs],dep+1))
  else:
   cells+=1;bad+=not ok;worst=max(worst,rad);min_speed=min(min_speed,lo);maxangle=max(maxangle,ang)
 return dict(pass_guard=bad==0,refused_cells=int(bad),cells=cells,rad_bound=float(worst),min_speed=float(min_speed),align_angle_bound=float(maxangle))
class Native:
 def __init__(self,ref):
  self.R=ref.bR;self.t=ref.bC-np.einsum('nij,nj->ni',self.R,np.stack([np.zeros(N_BONE),np.zeros(N_BONE),BONES-.5],1));self.q=Rotation.from_matrix(self.R).as_quat();self.d=.5*qmul(np.c_[self.t,np.zeros(N_BONE)],self.q)
 def data(self,P,packed=True):
  W=weights(P[:,2]+.5);W=np.floor(W*65535)/65535 if packed else W;S=W.sum(1)
  M=np.einsum('ni,ijk->njk',W,self.R);T=W@self.t;A=np.zeros((len(P),4));B=np.zeros_like(A)
  for j in range(N_BONE):
   sign=np.where(A@self.q[j]<0,-1.,1.);w=W[:,j]*sign;A+=w[:,None]*self.q[j];B+=w[:,None]*self.d[j]
  l=np.linalg.norm(A,axis=1);q=A/l[:,None];d=B/l[:,None];D=Rotation.from_quat(q).as_matrix();t=2*qmul(d,qcon(q))[:,:3]
  return M,T,D,t,S
def native_eval(native,P,mode,COR=None):
 M,T,D,d,S=native.data(P,packed=mode not in ['dqs_ideal','lbs_ideal','cor'])
 if mode in ['lbs','lbs_ideal']:return np.einsum('nij,nj->ni',M,P)+T,M
 if mode=='cor':
  return np.einsum('nij,nj->ni',D,P-COR)+np.einsum('nij,nj->ni',M,COR)+T,D
 # Native rigid keep-volume branch blends residual scale, here S*I.
 return np.einsum('nij,nj->ni',D,P*S[:,None])+d,D*S[:,None,None]
def cofactor_norm(J,N):
 a,b,c=J[:,:,0],J[:,:,1],J[:,:,2];K=np.stack([np.cross(b,c),np.cross(c,a),np.cross(a,b)],-1);det=np.sum(a*np.cross(b,c),1);return unit(np.einsum('nij,nj->ni',K,N)*np.where(det<0,-1.,1.)[:,None])
def cor_table(k):
 # Eq(1) pair similarity, Eq(4) triangle area centroid. Refine source integration to 161 axial rings and 64 circumferential.
 P,N,F,S=mesh(k,161,64);T=P[F];A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2;V=T.mean(1);W=weights(S)[F].mean(1);ss=np.linspace(0,1,161);Q=weights(ss);out=[]
 for q in Q:
  sim=np.zeros(len(F))
  for i in range(N_BONE):
   for j in range(i+1,N_BONE):
    if q[i]*q[j]>0:
     diff=q[i]*W[:,j]-q[j]*W[:,i];sim+=q[i]*q[j]*W[:,i]*W[:,j]*np.exp(-diff*diff/.1**2)
  a=A*sim;out.append((a@V)/max(a.sum(),1e-30))
 return CubicSpline(ss,np.array(out),axis=0)
def jac(fn,P,h=1e-5):
 out=[]
 for j in range(3):
  a=P.copy();b=P.copy();a[:,j]+=h;b[:,j]-=h;out.append((fn(a)-fn(b))/(2*h))
 return np.stack(out,-1)
def error(a,b):return np.linalg.norm(a-b,axis=-1)
def ang(a,b):return np.degrees(np.arccos(np.clip(np.sum(unit(a)*unit(b),axis=-1),-1,1)))
def report(P,N,F,refp,refn,fn,shaderN=None,jfn=None):
 Q=fn(P);J=jac(fn if jfn is None else jfn,P);dn=cofactor_norm(J,N);n=dn if shaderN is None else shaderN;d=error(Q,refp)
 # true finite mesh geometry versus reference finite mesh, independent from shader normals.
 gn=geomnormal(Q,F);rg=geomnormal(refp,F);det=np.linalg.det(J)
 return Q,n,dict(pos_rms=float(np.sqrt(np.mean(d*d))),pos_p95=float(np.quantile(d,.95)),pos_max=float(d.max()),normal_p95=float(np.quantile(ang(n,refn),.95)),differential_normal_p95=float(np.quantile(ang(dn,refn),.95)),geometric_normal_p95=float(np.quantile(ang(gn,rg),.95)),jac_det_p05=float(np.quantile(det,.05)),jac_det_p95=float(np.quantile(det,.95)),jac_det_min=float(det.min()),jac_nonpositive=int(np.count_nonzero(det<=0)),jac_median_abs_error=float(np.median(abs(det-1))),volume_ratio=float(volume(Q,F)/volume(P,F)))
def main(k):
 P,N,F,S=mesh(k);rad=float(np.max(np.linalg.norm(P[:,:2],axis=-1)));COR=cor_table(k);prev=None
 poses=[(0.,0.),(.45,1.2),(.9,2.6),(1.35,4.5),(1.8,6.2),(2.6,7.5)]
 if k=='shoulder':poses=[(0,0),(.35,.6),(.7,1.4),(1.05,2.),(1.45,3.),(2.2,4.)]
 for z,(amp,tw)in enumerate(poses):
  r=Ref(k,amp,tw);rr=Ref(k,amp,tw,4097);refdiff=float(error(r.C(np.linspace(0,1,513)),rr.C(np.linspace(0,1,513))).max())
  ch=Chain(r);G=guard([ch],rad);continuous=guard([prev,ch],rad)if prev is not None else G;prev=ch
  ss=np.linspace(0,1,2049);K=frame(k,ss,amp,tw)[1];refcondition=float(2*np.linalg.norm(K,axis=1).max()*rad)
  print(json.dumps(dict(kind=k,pose=z,amp=amp,twist=tw,vertices=len(P),triangles=len(F),radius=rad,reference_rad_bound_sample=refcondition,ref_integrator_convergence=refdiff,guard=G,linear_control_pose_interval_guard=continuous)),flush=True)
  if refcondition>=.98:continue
  refp=ref_eval(r,P);J=jac(lambda X:ref_eval(r,X),P);refn=cofactor_norm(J,N);refvol=volume(refp,F)/volume(P,F);nat=Native(r)
  save=dict(refP=refp,refN=refn,F=F,restP=P,restN=N,refvolume=refvol)
  for mode in ['lbs','lbs_ideal','dqs_native','dqs_ideal','cor','chain_uncorrected','chain_volume','guarded']:
   jfn=None
   if mode in ['lbs','lbs_ideal','dqs_native','dqs_ideal','cor']:
    fn=lambda X,m=mode:native_eval(nat,X,m,COR(X[:,2]+.5)if m=='cor'else None)[0]
    Q,M=native_eval(nat,P,mode,COR(S)if mode=='cor'else None);shader=cofactor_norm(M,N)
    if mode in ['lbs','dqs_native']:jfn=lambda X,m=('lbs_ideal' if mode=='lbs'else'dqs_ideal'):native_eval(nat,X,m)[0]
   else:
    if mode=='guarded' and not G['pass_guard']:
     fn=lambda X:native_eval(nat,X,'dqs_native')[0];Q,M=native_eval(nat,P,'dqs_native');shader=cofactor_norm(M,N);jfn=lambda X:native_eval(nat,X,'dqs_ideal')[0]
    else:
     if not G['pass_guard'] and mode=='chain_volume':continue
     fn=lambda X,corr=mode!='chain_uncorrected':correct(X,*ch.data(X[:,2]+.5),warp=corr)[0];shader=None
   q,n,o=report(P,N,F,refp,refn,fn,shader,jfn)
   print(json.dumps(dict(kind=k,pose=z,method=mode,reference_volume_ratio=refvol,reference_jac_maxerr=float(np.max(abs(np.linalg.det(J)-1))),**o)),flush=True)
   save[mode+'P']=q;save[mode+'N']=n
  np.savez(f'{k}.{z}.npz',**save)
if __name__=='__main__':
 import sys
 for k in sys.argv[1:]or['elbow','shoulder','twist']:main(k)

