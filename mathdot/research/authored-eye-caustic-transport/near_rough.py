from model import *
def diagnostic(E,theta,distance=None,rough=0,n=96,pow2=20):
 U=qmc.Sobol(6,scramble=True,seed=928).random_base2(pow2);r=E.A.cap*np.sqrt(U[:,0]);ph=2*np.pi*U[:,1];P=np.c_[r*np.cos(ph),r*np.sin(ph),E.A.sag(r)];L0=lightdirs(theta,U[:,2:4],0)
 if distance is not None:
  source=distance*L0;L=unit(source-P);atten=distance**2/np.sum((source-P)**2,1)
 else:L=L0;atten=np.ones(len(P))
 N=normal_at(E.A,P);w=np.maximum(0,np.sum(N*L,1))*np.sqrt(1+E.A.grad(r)**2)*atten*np.pi*E.A.cap**2/len(U)
 if rough:
  # diagnostic only: random tangent slope normal perturbation, not rigorous microfacet BTDF with masking.
  axis=np.eye(3)[np.argmin(abs(N),axis=1)];X=unit(np.cross(axis,N));Y=np.cross(N,X);rr=np.sqrt(-2*np.log(np.maximum(1e-20,1-U[:,4])))*rough;eta=2*np.pi*U[:,5];N1=unit(N+rr[:,None]*(np.cos(eta)[:,None]*X+np.sin(eta)[:,None]*Y))
  D,T,v=snell(-L,N1,1,E.n1);Q,v2=inter(E.B,P,D);L2,T2,v3=snell(D,normal_at(E.B,Q),E.n1,E.n2);Q2,v4=irishit(E,Q,L2);T=np.where(v&v2&v3&v4,T*T2,0);I=splat(E,Q2[:,:2],w*T,n)
 else:
  q,T,v=trace_after(E,P,-L);I=splat(E,q[:,:2],w*T,n)
 return I
def checks():
 E=eye();m=mask(E,96)
 for th in [30,60,80]:
  ref=diagnostic(E,th)
  for d in [20,50,200,1000]:
   a=diagnostic(E,th,distance=d);print('point',th,d,'dir atlas raw relative',rel(ref,a,m),'flux error',abs(ref[m].sum()/a[m].sum()-1),flush=True)
  for rough in [.01,.03,.08]:
   a=diagnostic(E,th,rough=rough);print('rough diagnostic',th,rough,'sharp atlas L2',rel(ref,a,m),'flux err',abs(ref[m].sum()/a[m].sum()-1),flush=True)
if __name__=='__main__':checks()
