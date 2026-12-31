"""Practical projected-radiance closure, compressed two-vector approximation, mixed-normal refusals."""
from closure import *
def compressed(C):
 rho=C[0]+AL*C[1];m=C[1]
 K=m*(rho-D*m)/(D*(1-D*m))
 return np.stack([rho-AL*m,m,K])
def run():
 rng=np.random.default_rng(72632);uv=qmc.Sobol(4,scramble=True,seed=88).random_base2(12)
 V=direction(uv[:,0],uv[:,1]*2*PI);L=direction(uv[:,2],uv[:,3]*2*PI);F=basis(V,L);mu=L[:,1,None]
 for kind in ['uniform','correlated','anticorrelated','binary','smooth','dark','nearwhite']:
  stats=[]
  for k in range(100):
   n=64;r=rng.uniform(0,1,n);rho=rng.uniform(.03,.98,(n,3))
   if kind=='correlated':rho=np.clip(.1+r[:,None]*np.array([.9,.3,.5])+rng.normal(0,.04,(n,3)),0,1)
   if kind=='anticorrelated':rho=np.clip(.95-r[:,None]*np.array([.9,.4,.6])+rng.normal(0,.04,(n,3)),0,1)
   if kind=='binary':r=(r>.5).astype(float);rho=np.where(r[:,None]>.5,np.array([.95,.65,.35]),np.array([.05,.2,.45]))
   if kind=='smooth':r=.35+.02*r;rho=.35+.01*rho
   if kind=='dark':rho*=.15
   if kind=='nearwhite':rho=.92+.08*rho
   w=rng.uniform(.01,1,n);w/=w.sum();C=sum(x*coef(y,z) for x,y,z in zip(w,r,rho))
   ref=evaluate(C,F)*mu;prior=evaluate(coef(w@r,w@rho),F)*mu
   K=compressed(C);p=evaluate(K,F)*mu;bound=np.max(abs(K[2]-C[2]))*AL**2/PI
   # Store mean albedo and weighted B only, 6 half values; reconstruct compensation at shader input.
   packed=np.stack([C[0]+AL*C[1],C[1]]).astype(np.float16).astype(float)
   K16=compressed(np.stack([packed[0]-AL*packed[1],packed[1],np.zeros(3)]))
   p16=evaluate(K16,F)*mu
   exact16=evaluate(C.astype(np.float16).astype(float),F)*mu
   err=np.max(abs(p-ref));stats.append([norm(prior,ref),norm(p,ref),norm(p16,ref),norm(exact16,ref),bound,err])
  S=np.array(stats);print('RADIANCE',kind,'median',np.median(S,axis=0),'max',S.max(0),'admit .001',np.sum(S[:,4]<=.001),'bound violations',np.sum(S[:,5]>S[:,4]+1e-12))
 # Negative: varying actual normals; force co-normal representation only for zero tilt.
 for deg in [0,2,5,15,30,45]:
  theta=np.deg2rad(deg)
  def rot(d,s):
   a=theta*s;c=np.cos(a);sn=np.sin(a)
   return np.column_stack([c*d[:,0]-sn*d[:,1],sn*d[:,0]+c*d[:,1],d[:,2]])
  r1=.88;r2=.22;rho1=np.array([.86,.57,.25]);rho2=np.array([.2,.7,.9]);C=.5*(coef(r1,rho1)+coef(r2,rho2))
  REF=0
  for s,r,rho in [(1,r1,rho1),(-1,r2,rho2)]:
   v=rot(V,s);l=rot(L,s);valid=(v[:,1]>0)&(l[:,1]>0)
   P=np.zeros((len(V),3));P[valid]=evaluate(coef(r,rho),basis(v[valid],l[valid]))*l[valid,1,None]
   REF+=.5*P
  approx=evaluate(C,F)*mu
  print('mixed normal',deg,'projected RMS',norm(approx,REF),'max abs',np.max(abs(approx-REF)))
if __name__=='__main__':run()
