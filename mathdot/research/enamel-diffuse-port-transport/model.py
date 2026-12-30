import numpy as np
from dataclasses import dataclass
from scipy.stats import qmc
PI=np.pi
@dataclass
class Slab:
 T:float;ss:float;sa:float;g:float=.96;eta:float=1.63;mix:float=0.
def preset(depth,c,kind='forward'):
 # mm, illustrative red/green/blue: red/green scattering motivated by dental optics literature,
 # blue extension/absorption/phase mix are synthetic, not measured tooth reconstruction.
 return Slab(depth,[6.,10.5,15.][c],[.03,.05,.10][c],.96,1.63,0. if kind=='forward' else .08)
def unit(x):return x/np.maximum(1e-30,np.linalg.norm(x,axis=-1,keepdims=True))
def fres(c,eta):
 c=np.clip(c,0,1);sin2=eta*eta*(1-c*c);ct=np.sqrt(np.maximum(0,1-sin2))
 rs=(eta*c-ct)/np.maximum(1e-30,eta*c+ct);rp=(c-eta*ct)/np.maximum(1e-30,c+eta*ct)
 F=np.where(sin2>=1,1.,.5*(rs*rs+rp*rp));return np.clip(F,0,1),ct
def lambert(rng,n,sign=-1.):
 z=np.sqrt(rng.random(n));p=2*PI*rng.random(n);r=np.sqrt(1-z*z)
 return np.stack([r*np.cos(p),r*np.sin(p),sign*z],axis=1)
def hg_phase(c,g):
 return (1-g*g)/(4*PI*np.maximum(1e-20,(1+g*g-2*g*c)**1.5)) if abs(g)>1e-12 else np.ones_like(c)/(4*PI)
def scatter(d,rng,g,mix):
 u=rng.random(len(d));p=2*PI*rng.random(len(d))
 if abs(g)<1e-12:c=2*u-1
 else:c=(1+g*g-((1-g*g)/(1-g+2*g*u))**2)/(2*g)
 if mix>0:
  sel=rng.random(len(d))<mix;c[sel]=2*rng.random(sel.sum())-1
 c=np.clip(c,-1,1);r=np.sqrt(1-c*c)
 ref=np.where((np.abs(d[:,2])>.9)[:,None],np.array([1.,0,0])[None,:],np.array([0.,0,1])[None,:])
 T=unit(np.cross(ref,d));B=np.cross(d,T)
 return unit(c[:,None]*d+r[:,None]*(np.cos(p)[:,None]*T+np.sin(p)[:,None]*B))
def trace(S,mu,N=80000,seed=41,mode='black',cap=1000):
 # z positive inside; top z=0, bottom z=T. Top incidence outside d_z=+mu; azimuth0.
 rng=np.random.default_rng(seed);p=np.zeros((N,3));d=np.zeros((N,3));w=np.ones(N);m=np.zeros(N,int);s=np.zeros(N,int)
 bottom=np.zeros(N,bool);escaped=np.zeros(N,bool);escside=np.zeros(N,int);direct=0.;topdepth=np.zeros(N)
 if mode=='bottom':p[:,2]=S.T;d=lambert(rng,N,-1)
 else:
  direct,cz=fres(mu,1/S.eta);d[:]=[np.sqrt(1-mu*mu)/S.eta,0,cz];w*=1-direct
 initial=w.sum();alive=np.arange(N)
 for event in range(cap):
  if not len(alive):break
  ix=alive;z=p[ix,2];dz=d[ix,2]
  t=np.where(dz>0,(S.T-z)/np.maximum(dz,1e-30),-z/np.minimum(dz,-1e-30));t=np.maximum(0,t)
  free=rng.exponential(1/S.ss,len(ix)) if S.ss>0 else np.full(len(ix),np.inf)
  vol=free<t;dist=np.where(vol,free,t)
  p[ix]+=dist[:,None]*d[ix];w[ix]*=np.exp(-S.sa*dist)
  j=ix[vol];s[j]+=1;d[j]=scatter(d[j],rng,S.g,S.mix)
  b=ix[~vol];top=b[d[b,2]<0];low=b[d[b,2]>=0]
  if len(top):
   p[top,2]=0.;F,ct=fres(-d[top,2],S.eta);re=rng.random(len(top))<F
   out=top[~re];escaped[out]=True;escside[out]=1;d[out,:2]*=S.eta;d[out,2]=-ct[~re]
   d[top[re],2]*=-1
  if len(low):
   p[low,2]=S.T
   if mode in ['black','bottom']:bottom[low]=True
   elif mode=='free':
    F,ct=fres(d[low,2],S.eta);re=rng.random(len(low))<F
    out=low[~re];escaped[out]=True;escside[out]=2;d[out,:2]*=S.eta;d[out,2]=ct[~re];d[low[re],2]*=-1
   else:
    m[low]+=1;d[low]=lambert(rng,len(low),-1)
  alive=ix[~(escaped[ix]|bottom[ix])]
 # alive carries residual positive weight, all not escaped/bottom, cap missing mass bound.
 unresolved=w[alive].sum()/N if len(alive) else 0.
 return dict(d=d,p=p,w=w,order=m,scatter=s,escape=escaped,side=escside,bottom=bottom,unresolved=unresolved,direct=direct,initial=initial/N,N=N)
def hist(R,M=12,P=24,rho=1.,minscatter=0,maxscatter=10**9,side=1):
 sel=R['escape']&(R['side']==side)&(R['scatter']>=minscatter)&(R['scatter']<=maxscatter)
 d=R['d'][sel];mu=np.abs(d[:,2]);phi=np.arctan2(d[:,1],d[:,0])%(2*PI)
 i=np.minimum(M-1,np.floor(mu*M).astype(int));j=np.floor(phi/(2*PI)*P).astype(int)%P
 mass=R['w'][sel]*rho**R['order'][sel]
 return np.bincount(i*P+j,mass,minlength=M*P).reshape(M,P)/R['N']
def bottom_mass(R):return R['w'][R['bottom']].sum()/R['N']
def energy(R,rho=1.):
 e=(R['w'][R['escape']]*rho**R['order'][R['escape']]).sum()/R['N']
 return e,bottom_mass(R),R['unresolved'],R['direct']
def single_density(S,mu,muo,phi):
 # Outgoing power density per external solid angle per unit incident flux, one volume event and direct top transmission only.
 fi,ci=fres(mu,1/S.eta);fo,co=fres(muo,1/S.eta)
 cosang=np.sqrt(1-ci*ci)*np.sqrt(1-co*co)*np.cos(phi)-ci*co
 phase=(1-S.mix)*hg_phase(cosang,S.g)+S.mix/(4*PI)
 sig=S.ss+S.sa;x=sig*(1/ci+1/co)
 z=np.divide(-np.expm1(-x*S.T),x,out=np.full_like(x,S.T),where=x>1e-15)
 return (1-fi)*(1-fo)*S.ss/ci*phase*z*muo/(S.eta*S.eta*co)
def ball_T(S,mu):
 f,c=fres(mu,1/S.eta);return (1-f)*np.exp(-(S.ss+S.sa)*S.T/c)
def ballistic_return(S):
 x,w=np.polynomial.legendre.leggauss(256);mu=(x+1)/2;F,ct=fres(mu,S.eta)
 return np.sum(w*.5*2*mu*F*np.exp(-2*(S.ss+S.sa)*S.T/mu))
def check():
 # No-volume-scatter special case; scalar recurrence reference.
 S=Slab(.8,0.,.15,.96,1.63);r=trace(S,.5,150000,31,'bottom');R=bottom_mass(r)
 print('ballistic bottom return MC vs exact',R,ballistic_return(S), 'energy',energy(r),flush=True)
 for mu in [.15,.5,.9]:
  T=trace(S,mu,100000,41,'black');Y=trace(S,mu,100000,88,'full')
  print('ballistic top',mu,'T actual, analytical',bottom_mass(T),ball_T(S,mu),'full energies',[(rho,energy(Y,rho)) for rho in [.2,.5,.9]],flush=True)
 for t in [.3,1.,2.]:
  for c in [0,1,2]:
   S=preset(t,c);R=trace(S,.7,50000,51,'black');B=trace(S,.5,50000,61,'bottom')
   print('enamel sample',t,c,'top escape,bottom,unresolved,F',energy(R),'bottom launch',energy(B),flush=True)
if __name__=='__main__':check()
