"""Independent diffuse transport in convex extruded triangular grooves.
Crossed-string view factors integrate infinitely long Lambertian patch strips.
No EON assumptions in reference. Wall albedo is uniform gray for geometry fit."""
from closure import *
from scipy.spatial.distance import cdist
def geometry(depth,n):
 v=np.array([[-.5,0],[0,-depth],[.5,0]])
 t=np.linspace(0,1,n+1)
 edges=np.concatenate([v[j]+t[:,None]*(v[j+1]-v[j]) for j in [0,1]])
 A=np.concatenate([edges[:n],edges[n+1:-1]])
 B=np.concatenate([edges[1:n+1],edges[n+2:]])
 E=B-A;length=np.linalg.norm(E,axis=1);norm=np.column_stack([-E[:,1],E[:,0]])/length[:,None]
 # Hottel crossed strings in extruded 2D: exchange between opposite strips.
 X=.5*abs(cdist(A,B)+cdist(B,A)-cdist(A,A)-cdist(B,B))
 X[:n,:n]=0;X[n:,n:]=0
 F=X/length[:,None]
 assert np.max(F.sum(1))<=1+1e-10
 return A,B,norm,length,F
def visible(A,B,N,L):
 # rays traveling toward source/view; both upper opening and facing needed.
 d=L[:,[0,1]];x=d[:,0]/np.maximum(d[:,1],1e-12)
 u=A[None,:,0]-x[:,None]*A[None,:,1];v=B[None,:,0]-x[:,None]*B[None,:,1]
 lo=np.minimum(u,v);hi=np.maximum(u,v)
 vis=np.clip((np.minimum(hi,.5)-np.maximum(lo,-.5))/np.maximum(hi-lo,1e-30),0,1)
 active=abs(hi-lo)<1e-12;vis=np.where(active,(abs(lo)<=.5).astype(float),vis)
 return np.maximum(0,d@N.T)*vis
def reference(depth,n,rho,V,L,rot=24):
 A,B,N,lenp,F=geometry(depth,n)
 # solve patches via positive Lambertian reciprocity transport
 P=np.linalg.solve(np.eye(len(F))-rho*F,rho*np.eye(len(F)))/PI
 M=np.zeros((len(V),len(L)));single=M.copy();cover=0.
 for phi in np.arange(rot)*2*PI/rot:
  def rotate(d):
   c=np.cos(phi);s=np.sin(phi)
   return np.column_stack([c*d[:,0]+s*d[:,2],d[:,1],-s*d[:,0]+c*d[:,2]])
  I=visible(A,B,N,rotate(L));O=visible(A,B,N,rotate(V))*lenp[None,:]/V[:,1,None]
  M+=O@P@I.T/rot;single+=rho/PI*(O@I.T)/rot;cover=max(cover,np.max(abs(O.sum(1)-1)))
 return M,single,cover
def mc_check(depth,n):
 A,B,N,lenp,F=geometry(depth,n);rng=np.random.default_rng(73);m=262144
 # direct projected cosine hemisphere rays; sample uniform physical strip length.
 for p in [0,n//2,n-1,n,n+n//2,2*n-1]:
  uv=rng.random((m,3));pos=A[p]+uv[:,0,None]*(B[p]-A[p])
  r=np.sqrt(uv[:,1]);phi=2*PI*uv[:,2];t=np.array([N[p,1],-N[p,0]])
  d=np.sqrt(1-r*r)[:,None]*N[p]+(r*np.cos(phi))[:,None]*t
  q=np.array([0,-depth]);other=np.array([.5,0]) if p<n else np.array([-.5,0]);e=other-q
  div=d[:,0]*e[1]-d[:,1]*e[0];z=q-pos
  tt=(z[:,0]*e[1]-z[:,1]*e[0])/np.where(abs(div)>1e-14,div,np.nan)
  u=(z[:,0]*d[:,1]-z[:,1]*d[:,0])/np.where(abs(div)>1e-14,div,np.nan)
  hit=(tt>0)&(u>=0)&(u<=1)
  # if candidate lies on opposite wall, convex cavity guarantees hit before escape.
  print('MC view factor',depth,p,F[p].sum(),np.mean(hit),'delta',abs(F[p].sum()-np.mean(hit)))
def burley(V,L,r,rho):
 dot=np.sum(V[:,None,:]*L[None,:,:],axis=-1)
 fd90=2*.5*(1+dot)*r-.5
 return rho*(1+fd90*(1-V[:,1,None])**5)*(1+fd90*(1-L[None,:,1])**5)*L[None,:,1]/PI
def eon_matrix(V,L,r,rho):
 C=coef(r,np.array([rho]))
 return evaluate(C,basis(V[:,None,:],L[None,:,:]))[...,0]*L[None,:,1]
def fit_model(fn,R,V,L,rho):
 train=np.arange(len(V))%2==0;held=~train
 opt=minimize_scalar(lambda r:norm(fn(V[train],L,r,rho),R[train]),bounds=(0.,1.),method='bounded')
 P=fn(V,L,opt.x,rho)
 return opt.x,norm(P[held],R[held])
def run():
 z=np.array([.08,.17,.32,.5,.72,.9,1.]);phi=np.array([0,.35,.9,1.5,2.1,2.7,PI])
 V=direction(z,np.zeros_like(z));L=direction(np.repeat(z,len(phi)),np.tile(phi,len(z)))
 for dep in [.03,.2,.5,1.]:
  mc_check(dep,32)
  for rho in [.15,.5,.9,1.]:
   R,S,cover=reference(dep,64,rho,V,L,48)
   small,_,_=reference(dep,24,rho,V,L,48)
   fine,_,_=reference(dep,96,rho,V,L,64)
   b=fit_model(burley,fine,V,L,rho);e=fit_model(eon_matrix,fine,V,L,rho)
   lam=rho*L[:,1]/PI
   print('cavity',dep,rho,'coverage',cover,'24-to96',norm(small,fine),'64-to96',norm(R,fine),'single loss',norm(S,R),
    'Lambert',norm(np.broadcast_to(lam,fine.shape)[1::2],fine[1::2]),'Burley fit',b,'EON fit',e,flush=True)
 # independent white furnace across full incoming hemisphere and several V:
 uv=qmc.Sobol(2,scramble=True,seed=7).random_base2(12);L=direction(np.sqrt(uv[:,0]),uv[:,1]*2*PI)
 for d in [.2,.5,1.]:
  R,_,cov=reference(d,64,1.,V,L,24);albedo=PI*np.mean(R/L[:,1],axis=1)
  print('cavity white furnace',d,'coverage',cov,'albedo',albedo,flush=True)
if __name__=='__main__':run()
