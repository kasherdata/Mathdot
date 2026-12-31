"""Exact EON coefficient footprint closure, independent directional quadrature and finite lights."""
import numpy as np
from scipy.stats import qmc
from scipy.special import comb
from scipy.optimize import minimize_scalar
PI=np.pi
AL=.5-2/(3*PI)
BE=2/3-28/(15*PI)
D=AL-BE
def h_exact(mu):
 mu=np.clip(np.asarray(mu),0,1);s=np.sqrt(np.maximum(0,1-mu*mu))
 g=(s*(np.arccos(mu)-s*mu)+2*s*mu*(1+s+s*s)/(3*(1+s))-2*s/3)/PI
 return np.maximum(0,AL-g)
def h_pub(mu):
 t=1-mu;return np.maximum(0,AL-t*(.0571085289+t*(.491881867+t*(-.332181442+t*.0714429953))))
def angular(V,L):
 i=L[...,1];o=V[...,1];s=np.sum(L*V,axis=-1)-i*o
 return np.where(s>0,s/np.maximum(np.maximum(i,o),1e-30),s),i,o
def basis(V,L,h=h_exact):
 s,i,o=angular(V,L);return np.stack(np.broadcast_arrays(np.ones_like(s),s,h(i)*h(o)),axis=-1)
def coef(r,rho):
 # residual product factorized algebraically from published EON.
 A=1/(1+AL*r);B=r*A;E=1-D*B
 rm=rho*rho*E/(1-rho*(1-E))
 return np.stack([rho*A,rho*B,rm*B/D],axis=-2)
def eon_direct(V,L,r,rho):
 s,i,o=angular(V,L);A=1/(1+AL*r);B=r*A;avg=1-D*B
 miss_i=B*h_exact(i);miss_o=B*h_exact(o);rm=rho*rho*avg/(1-rho*(1-avg))
 ss=rho*(A+B*s[...,None]);ms=rm*(miss_i*miss_o)[...,None]/max(1e-30,1-avg)
 return (ss+ms)/PI
def evaluate(C,F):return np.einsum('...k,...kc->...c',F,C)/PI
def direction(mu,phi):
 s=np.sqrt(1-mu*mu);return np.stack([s*np.cos(phi),mu,s*np.sin(phi)],axis=-1)
def norm(P,R):return np.linalg.norm(P-R)/max(np.linalg.norm(R),1e-30)
def run():
 rng=np.random.default_rng(7194);N=4096
 uv=qmc.Sobol(4,scramble=True,seed=4).random_base2(12);L=direction(uv[:,0]**2,uv[:,1]*2*PI);V=direction(uv[:,2]**2,uv[:,3]*2*PI)
 F=basis(V,L);mx=0.;pr=0
 for k in range(64):
  r=rng.uniform(0,1);rho=rng.uniform(0,1,3);C=coef(r,rho)
  r1=eon_direct(V,L,r,rho);p=evaluate(C,F)
  mx=max(mx,np.max(abs(r1-p)));pr=min(pr,p.min())
 print('direct EON closure',64*N,'max abs',mx,'min',pr)
 # Furnace with exact azimuth integration: positive cos and negative cos each integrate +/-2.
 z,w=np.polynomial.legendre.leggauss(768);mu=(z+1)/2;w=w/2
 errors=[]
 for r in np.linspace(0,1,16):
  for v in np.r_[0.,np.linspace(.01,1,15)]:
   # Eon projected signed s/t azimuth average; integral over azimuth.
   sin=np.sqrt(1-mu*mu)*np.sqrt(1-v*v)
   Sav=sin*(1/np.maximum(mu,v)-1)/PI
   Q=np.array([np.sum(2*w*mu),np.sum(2*w*mu*Sav),np.sum(2*w*mu*h_exact(mu)*h_exact(v))])
   val=Q@coef(r,np.ones(3));errors.append(abs(val-1).max())
 print('white furnace',len(errors),'max independent quadrature',max(errors))
 print('h exact weighted mean',np.sum(2*w*mu*h_exact(mu)),D,'published h max',np.max(abs(h_exact(np.linspace(0,1,10001))-h_pub(np.linspace(0,1,10001)))))
 # Independent area mixture of patches with common macro normal and same illumination.
 for kind in ['uniform','correlated','anticorrelated','binary','smooth','dark','nearwhite']:
  stats=[]
  for k in range(100):
   n=64;rr=rng.uniform(0,1,n);rho=rng.uniform(.03,.98,(n,3))
   if kind=='correlated':rho=np.clip(.1+rr[:,None]*np.array([.9,.3,.5])+rng.normal(0,.04,(n,3)),0,1)
   if kind=='anticorrelated':rho=np.clip(.95-rr[:,None]*np.array([.9,.4,.6])+rng.normal(0,.04,(n,3)),0,1)
   if kind=='binary':
    rr=(rr>.5).astype(float);rho=np.where(rr[:,None]>.5,np.array([.95,.65,.35]),np.array([.05,.2,.45]))
   if kind=='smooth':rr=.35+.02*rr;rho=.35+.01*rho
   if kind=='dark':rho*=.15
   if kind=='nearwhite':rho=.92+.08*rho
   W=rng.uniform(.01,1,n);W/=W.sum()
   coeffs=np.array([coef(r,c) for r,c in zip(rr,rho)]);C=np.einsum('n,nkc->kc',W,coeffs)
   R=sum(w*eon_direct(V,L,r,c) for r,c,w in zip(rr,rho,W))
   p=evaluate(C,F); p16=evaluate(C.astype(np.float16).astype(float),F)
   pub=evaluate(C,basis(V,L,h_pub))
   # Strong fitted effective EON roughness with exact mean single-scatter color; also conventional mips.
   mr=W@rr;mc=W@rho
   guess=evaluate(coef(mr,mc),F);fit=minimize_scalar(lambda r:norm(evaluate(coef(r,mc),F[::4]),R[::4]),bounds=(0,1),method='bounded')
   opt=evaluate(coef(fit.x,mc),F)
   # Fit a physically admissible effective roughness and RGB albedo per channel, using exact first moment ratio.
   effB=C[1]/mc;effr=effB/np.maximum(1-AL*effB,1e-20)
   eff=np.column_stack([evaluate(coef(r,np.array([c])),F)[:,0] for r,c in zip(effr,mc)])
   # Positive lower approximation dropping multiple scattering. Bound max omission by C2*AL².
   cheap=evaluate(np.vstack([C[:2],np.zeros(3)]),F)
   skipbound=np.max(C[2])*AL*AL/PI
   # Simple linear-basis mip alternative: average albedo and exact mean coefficient B, no compensation mixture.
   stats.append([norm(p,R),norm(p16,R),norm(pub,R),norm(guess,R),norm(opt,R),norm(eff,R),
                 norm(cheap,R),skipbound,np.max(abs(cheap-R)),np.max(abs(p-R))])
  S=np.array(stats);print(kind,'median',np.median(S,axis=0),'max',S.max(0),'skip .001',np.sum(S[:,7]<.001),'bound vio',np.sum(S[:,8]>S[:,7]+1e-12))
 # Strong finite wide source: cosine-weighted solid angles sampled with Sobol, moving view/light center.
 uv=qmc.Sobol(2,scramble=True,seed=55).random_base2(11);L=direction(np.sqrt(uv[:,0]),uv[:,1]*2*PI)
 for width in [.035,.12,.4,.85]:
  R=[];P=[];Q=[]
  for k in range(32):
   v=direction(np.array(.1+.8*(.5+.5*np.sin(k*.2))),np.array(k*.13));lc=direction(np.array(.15+.75*(.5+.5*np.cos(k*.19))),np.array(k*.17))
   light=np.exp((L@lc-1)/width**2);light/=light.sum()
   r=np.array([.04,.96]);rho=np.array([[.08,.25,.55],[.98,.64,.22]]);area=np.array([.3+.2*np.sin(k*.16),.7-.2*np.sin(k*.16)])
   C=sum(w*coef(a,b) for a,b,w in zip(r,rho,area))
   R.append(sum(w*(light@eon_direct(v,L,a,b))*PI for a,b,w in zip(r,rho,area)))
   P.append(light@evaluate(C,basis(v,L))*PI)
   Q.append(light@evaluate(coef(area@r,area@rho),basis(v,L))*PI)
  R,P,Q=map(np.array,(R,P,Q))
  print('finite lights',width,'closure',norm(P,R),'ordinary',norm(Q,R),'motion ordinary',norm(np.diff(Q,axis=0),np.diff(R,axis=0)))
if __name__=='__main__':run()
