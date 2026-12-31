"""Boundary microstructure correction to homogenized laminate diffusion.
For vertical stripes the normal flux is D_z(x)*macro normal gradient.
Compare tensor + local conductivity multiplier vs strong fitted scalar + surface tint.
"""
from diffusion import *
def smooth_profile(P,k):
 n=P.shape[-1]//2
 q=np.concatenate([np.convolve(P[:n],np.ones(k)/k,'same'),np.convolve(P[n:],np.ones(k)/k,'same')])
 return q
def run():
 maxbal=0
 for contrast in ['moderate','strong']:
  d0=.275;d1=.095 if contrast=='moderate' else .035;a0=.008;a1=.065 if contrast=='moderate' else .18
  for pitch in [.2,.4,.8,1.6,3.2]:
   for phase in [0.,.5]:
    # All layer interface boundaries align to .025mm grid for these pitches/phases.
    x,z,dx,dz=grid(.025);D,A,v=layers(x,z,pitch,phase,'vertical',d0,d1,a0,a1)
    # Use smaller set of sources, first fits empirical baseline, heldouts differ in location/scale.
    S=[source(x,z,dx,dz,*c) for c in [(0.,.35,.45),(-.6,.5,.50),(.45,1.2,.65),(1.4,.2,.7)]]
    F=factor(D,D,A,dx,dz);R=[]
    for s in S:
     r,b,m=solve(F,D,D,A,s,dx,dz);R.append(r);maxbal=max(maxbal,abs(b-1))
    R=np.array(R);am=A.mean();dz0=D.mean();dx0=1/np.mean(1/D);C=np.full_like(D,am)
    def predict(xx,zz):
     X=np.full_like(D,xx);Z=np.full_like(D,zz);f=factor(X,Z,C,dx,dz)
     return np.array([solve(f,X,Z,C,s,dx,dz)[0] for s in S])
    iso=predict(dz0,dz0);tensor=predict(dx0,dz0)
    coeff=np.r_[D[0],D[-1]]/dz0
    BC=tensor*coeff
    # optional normalizing to preserve original predicted total exit flux on each side independently.
    N=BC.copy();nx=len(x)
    for p in range(2):
     sl=slice(p*nx,(p+1)*nx);N[:,sl]*=tensor[:,sl].sum(1)[:,None]/np.maximum(N[:,sl].sum(1)[:,None],1e-30)
    # Strong empirical two-class surface texture gain fitted to first source, holdout others.
    # Fit separately to isotropic and tensor, no arbitrary fixed vein darkness.
    vein=np.r_[v[0],v[-1]]
    def empirical(P):
     gain=np.ones(2)
     for k in [0,1]:
      ids=vein==bool(k);gain[k]=(P[0,ids]@R[0,ids])/max(P[0,ids]@P[0,ids],1e-30)
     return P*np.where(vein,gain[1],gain[0])
    I=empirical(iso);J=empirical(tensor)
    models=[iso,tensor,I,J,BC,N]
    vals=[err(P[1:],R[1:]) for P in models]
    M=[np.array([smooth_profile(p,8) for p in P[1:]]) for P in [*models,R]]
    vals2=[err(p,M[-1]) for p in M[:-1]]
    total=[np.max(abs(P[1:].sum(1)/R[1:].sum(1)-1)) for P in models]
    print('BOUNDARY',contrast,pitch,phase,'raw',','.join('%.6g'%a for a in vals),'pixel .2mm',','.join('%.6g'%a for a in vals2),'flux total',','.join('%.6g'%a for a in total),flush=True)
 print('energy balance',maxbal,'columns iso/tensor/fittedIsoSurface/fittedTensorSurface/physicalBoundary/normalizedBoundary',flush=True)
 # Grid alignment/control: compare coarse exact material-interface planes to finer reference.
 for pitch in [.4,1.6]:
  RR=[];XX=[]
  for h in [.1,.05,.025]:
   x,z,dx,dz=grid(h);D,A,v=layers(x,z,pitch,0.,'vertical',.275,.035,.008,.18)
   F=factor(D,D,A,dx,dz);s=source(x,z,dx,dz,.12,.48,.5);r,b,m=solve(F,D,D,A,s,dx,dz);XX.append(x);RR.append(r)
  xx=XX[-1];R=RR[-1];print('ALIGNED convergence',pitch,[err(np.r_[np.interp(xx,x,r[:len(x)]),np.interp(xx,x,r[len(x):])],R) for x,r in zip(XX[:-1],RR[:-1])],flush=True)
if __name__=='__main__':run()
