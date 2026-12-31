"""Finite-volume diffusion in authored translucent stone layers.
Calculated diffusion PDE (not Cycles or full RTE), anisotropic homogenized tensor vs strong isotropic.
Units mm; positive conductance, Dirichlet face/outflow; fixed source normalization.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from scipy.optimize import minimize_scalar
def grid(h=.05,W=12.,H=4.):
 nx=round(W/h);nz=round(H/h);dx=W/nx;dz=H/nz
 x=(np.arange(nx)+.5)*dx-W/2;z=(np.arange(nz)+.5)*dz
 return x,z,dx,dz
def hm(a,b):return 2*a*b/(a+b)
def factor(Dx,Dz,A,dx,dz):
 nz,nx=A.shape;ids=np.arange(nz*nx).reshape(nz,nx);diag=A.copy();rs=[];cs=[];vs=[]
 # Symmetric positive finite-volume internal exchange.
 for a,b,g in [(ids[:,:-1],ids[:,1:],hm(Dx[:,:-1],Dx[:,1:])/dx**2),(ids[:-1],ids[1:],hm(Dz[:-1],Dz[1:])/dz**2)]:
  rs.extend([a.ravel(),b.ravel()]);cs.extend([b.ravel(),a.ravel()]);vs.extend([-g.ravel(),-g.ravel()])
  diag.ravel()[a.ravel()]+=g.ravel();diag.ravel()[b.ravel()]+=g.ravel()
 diag[:,0]+=2*Dx[:,0]/dx**2;diag[:,-1]+=2*Dx[:,-1]/dx**2
 diag[0]+=2*Dz[0]/dz**2;diag[-1]+=2*Dz[-1]/dz**2
 rs.append(ids.ravel());cs.append(ids.ravel());vs.append(diag.ravel())
 M=coo_matrix((np.concatenate(vs),(np.concatenate(rs),np.concatenate(cs))),shape=(nz*nx,nz*nx)).tocsc()
 return splu(M)
def source(x,z,dx,dz,center,width,dep):
 S=np.exp(-.5*((x[None,:]-center)/width)**2-.5*((z[:,None]-dep)/.15)**2);return S/(S.sum()*dx*dz)
def solve(F,Dx,Dz,A,S,dx,dz):
 U=F.solve(S.ravel()).reshape(S.shape)
 top=2*Dz[0]*U[0]/dz;bottom=2*Dz[-1]*U[-1]/dz
 left=2*Dx[:,0]*U[:,0]/dx;right=2*Dx[:,-1]*U[:,-1]/dx
 bal=(top.sum()+bottom.sum())*dx+(left.sum()+right.sum())*dz+np.sum(A*U)*dx*dz
 return np.r_[top,bottom],bal,U.min()
def layers(x,z,pitch,phase,axis,D0,D1,A0,A1,fraction=.25):
 # Aligned lamellae. Cell-center indicator; grid convergence separately tested.
 q=x[None,:]+np.zeros((len(z),1)) if axis=='vertical' else z[:,None]+np.zeros((1,len(x)))
 v=((q+phase*pitch)%pitch)<fraction*pitch
 return np.where(v,D1,D0),np.where(v,A1,A0),v
def err(P,R):return np.linalg.norm(P-R)/max(np.linalg.norm(R),1e-30)
def run():
 maxbal=0;minU=0;records=[]
 for contrast in ['moderate','strong']:
  d0=.275;d1=.095 if contrast=='moderate' else .035;a0=.008;a1=.065 if contrast=='moderate' else .18
  for axis in ['vertical','horizontal']:
   for pitch in [.4,.8,1.6,3.2]:
    for phase in [.1,.6]:
     x,z,dx,dz=grid(.05);D,A,v=layers(x,z,pitch,phase,axis,d0,d1,a0,a1)
     F=factor(D,D,A,dx,dz)
     cases=[(0.,.28,.35),(-.6,.48,.5),(.45,1.2,.65),(1.4,.18,.7)]
     S=[source(x,z,dx,dz,*c) for c in cases];R=[]
     for s in S:
      r,b,m=solve(F,D,D,A,s,dx,dz);R.append(r);maxbal=max(maxbal,abs(b-1));minU=min(minU,m)
     R=np.array(R);am=A.mean();arith=D.mean();harm=1/np.mean(1/D)
     Dx,Dz=(harm,arith) if axis=='vertical' else (arith,harm)
     C=np.full_like(D,am)
     def predict(xx,zz):
      X=np.full_like(D,xx);Z=np.full_like(D,zz);f=factor(X,Z,C,dx,dz)
      return np.array([solve(f,X,Z,C,s,dx,dz)[0] for s in S])
     iso=predict(arith,arith);tensor=predict(Dx,Dz)
     # Strong scalar calibrated to first source, holdout remaining.
     candidates=np.geomspace(d1,d0,12);Q=np.array([predict(d,d) for d in candidates]);pick=np.argmin(np.sum((Q[:,0]-R[0])**2,axis=1));fit=Q[pick]
     # Surface vein tint model: homogeneous transport then local surface attenuation, fit amplitude on training source.
     mask=np.r_[v[0],v[-1]]
     pred=iso*np.where(mask,.50,1.)
     k=np.sum(pred[0]*R[0])/np.maximum(np.sum(pred[0]**2),1e-30);surf=pred*k
     vals=[err(P[1:],R[1:]) for P in [iso,fit,tensor,surf]]
     totals=[np.max(abs(P[1:].sum(1)/R[1:].sum(1)-1)) for P in [iso,fit,tensor,surf]]
     print('CASE',contrast,axis,pitch,phase,'D tensor',Dx,Dz,'fit',candidates[pick],'heldout iso/fitted/tensor/surf',vals,'flux totals',totals,flush=True)
     records.append((contrast,axis,pitch,phase,vals))
 print('energy balance max',maxbal,'min solution',minU,flush=True)
 for contrast in ['moderate','strong']:
  for pitch in [.4,.8,1.6,3.2]:
   q=[x[-1] for x in records if x[0]==contrast and x[2]==pitch];print('MEDIAN',contrast,pitch,np.median(q,axis=0).tolist(),flush=True)
 # Grid convergence for fixed physical pitch and source.
 for axis in ['vertical','horizontal']:
  for pitch in [.4,1.6]:
   ref=[];xv=[]
   for h in [.10,.05,.025]:
    x,z,dx,dz=grid(h);D,A,v=layers(x,z,pitch,.1,axis,.275,.035,.008,.18)
    S=source(x,z,dx,dz,.12,.48,.5);F=factor(D,D,A,dx,dz);r,b,m=solve(F,D,D,A,S,dx,dz)
    ref.append(r);xv.append(x)
   fine=ref[-1];xx=xv[-1]
   print('CONVERGENCE',axis,pitch,[err(np.r_[np.interp(xx,x,r[:len(x)]),np.interp(xx,x,r[len(x):])],fine) for x,r in zip(xv[:-1],ref[:-1])],flush=True)
if __name__=='__main__':run()
