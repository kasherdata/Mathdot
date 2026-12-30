import numpy as np
from dataclasses import dataclass
from scipy.special import logsumexp
from scipy.stats import qmc
PI=np.pi
@dataclass
class Skin:
 epi:float=.08
 derm:float=1.6
 eta:float=1.4
 g:tuple=(.85,.80)
 ss0:tuple=(28.,18.)
 power:tuple=(1.2,1.2)
def scatter_coeff(S,lam):
 return np.asarray(S.ss0)*(np.asarray(lam)[...,None]/550.)**(-np.asarray(S.power))
def gauss(l,c,w):return np.exp(-.5*((l-c)/w)**2)
def pigments(lam):
 # Authored analytic spectral shapes, illustrative coefficients only. No physiological concentrations or clinical model.
 l=np.asarray(lam,float)
 m=(l/550.)**(-3.3)
 o=.10+3.6*gauss(l,415,17)+.95*gauss(l,542,9)+1.1*gauss(l,577,9)+.15*gauss(l,490,35)
 d=.12+3.2*gauss(l,430,19)+1.2*gauss(l,555,20)+.12*gauss(l,600,30)
 return m,o,d
def absorption(lam,melanin,blood,oxygen):
 m,o,d=pigments(lam)
 return np.stack([.10+melanin*m,.035+blood*(oxygen*o+(1-oxygen)*d)],axis=-1)
def unit(x):return x/np.maximum(1e-30,np.linalg.norm(x,axis=-1,keepdims=True))
def fres(c,eta):
 c=np.clip(c,0,1);sin2=eta*eta*(1-c*c);ct=np.sqrt(np.maximum(0,1-sin2))
 rs=(eta*c-ct)/np.maximum(1e-30,eta*c+ct);rp=(c-eta*ct)/np.maximum(1e-30,c+eta*ct)
 F=np.where(sin2>=1,1.,.5*(rs*rs+rp*rp));return np.clip(F,0,1),ct
def scatter(d,rng,g):
 u=rng.random(len(d));p=2*PI*rng.random(len(d))
 c=np.where(np.abs(g)<1e-12,2*u-1,(1+g*g-((1-g*g)/(1-g+2*g*u))**2)/(2*np.maximum(1e-20,g)))
 c=np.clip(c,-1,1);r=np.sqrt(1-c*c)
 ref=np.where((np.abs(d[:,2])>.9)[:,None],np.array([1.,0,0])[None,:],np.array([0.,0,1])[None,:])
 T=unit(np.cross(ref,d));B=np.cross(d,T)
 return unit(c[:,None]*d+r[:,None]*(np.cos(p)[:,None]*T+np.sin(p)[:,None]*B))
def trace(S,lam,mu=.7,N=45000,seed=91,cap=2500,stripe=()):
 rng=np.random.default_rng(seed);p=np.zeros((N,3));d=np.zeros((N,3));F0,cz=fres(mu,1/S.eta)
 d[:]=[np.sqrt(1-mu*mu)/S.eta,0,cz];lay=np.zeros(N,int);L=np.zeros((N,2));K=np.zeros((N,2),int)
 C=np.zeros((N,2,len(stripe)));D=np.zeros_like(C);Z=np.zeros((N,2));M=np.zeros(N);esc=np.zeros(N,bool);lost=np.zeros(N,bool);alive=np.arange(N)
 ss=scatter_coeff(S,lam);g=np.array(S.g);end=S.epi+S.derm;ks=np.array(stripe);events=0
 for step in range(cap):
  if not len(alive):break
  ix=alive;events+=len(ix);z=p[ix,2];dz=d[ix,2];ll=lay[ix]
  low=np.where(ll==0,S.epi,end);up=np.where(ll==0,0.,S.epi)
  tb=np.where(dz>0,(low-z)/np.maximum(dz,1e-30),(up-z)/np.minimum(dz,-1e-30));tb=np.maximum(0,tb)
  free=rng.exponential(1/ss[ll]);vol=free<tb;dist=np.where(vol,free,tb)
  L[ix,ll]+=dist
  if len(ks):
   dx=d[ix,0]*dist;mid=p[ix,0]+dx/2
   a=dist[:,None]*np.sinc(dx[:,None]*ks[None,:]/(2*PI))
   C[ix,ll]+=a*np.cos(mid[:,None]*ks);D[ix,ll]+=a*np.sin(mid[:,None]*ks)
   # upper bound on integral distance from launch: each segment endpoints max radius (convex norm).
   rad0=np.linalg.norm(p[ix,:2],axis=1);rad1=np.linalg.norm(p[ix,:2]+dist[:,None]*d[ix,:2],axis=1)
   Z[ix,ll]+=dist*np.maximum(rad0,rad1);M[ix]=np.maximum(M[ix],np.maximum(rad0,rad1))
  p[ix]+=dist[:,None]*d[ix]
  j=ix[vol];K[j,lay[j]]+=1;d[j]=scatter(d[j],rng,g[lay[j]])
  b=ix[~vol];down=d[b,2]>0;bl=lay[b]
  cross=b[((bl==0)&down)|((bl==1)&(~down))]
  lay[cross]=1-lay[cross];p[cross,2]=S.epi
  bot=b[(bl==1)&down];lost[bot]=True
  top=b[(bl==0)&(~down)]
  if len(top):
   p[top,2]=0.;fr,ct=fres(-d[top,2],S.eta);re=rng.random(len(top))<fr;out=top[~re]
   esc[out]=True;d[out,:2]*=S.eta;d[out,2]=-ct[~re];d[top[re],2]*=-1
  alive=ix[~(esc[ix]|lost[ix])]
 return dict(L=L[esc],K=K[esc],d=d[esc],p=p[esc],C=C[esc],D=D[esc],Z=Z[esc],M=M[esc],N=N,F0=F0,unresolved=len(alive)/N,lost=lost.mean(),events=events,lambda0=lam)
def direct_ref(R,lam,params,B=8):
 a=absorption(lam,*params);W=(1-R['F0'])*np.exp(-R['L']@a)/R['N']
 i=np.minimum(B-1,np.floor(-R['d'][:,2]*B).astype(int));return np.bincount(i,W,minlength=B)
def make_mis(S,mu=.7,N=45000,anchors=(400,475,550,625,700),seed=77,stripe=()):
 R=[trace(S,l,mu,N,seed+i,stripe=stripe) for i,l in enumerate(anchors)]
 data={key:np.concatenate([q[key] for q in R],axis=0) for key in ['L','K','d','p','C','D','Z','M']}
 data['N']=sum(q['N'] for q in R);data['F0']=R[0]['F0'];data['anchors']=np.array(anchors);data['unresolved']=np.array([q['unresolved'] for q in R]);data['events']=sum(q['events'] for q in R)
 sig=scatter_coeff(S,np.array(anchors));logp=data['K']@np.log(sig).T-data['L']@sig.T
 data['denom']=logsumexp(logp,axis=1)-np.log(len(anchors))
 print('MIS traces',mu,'escape per anchor',[len(q['L'])/q['N'] for q in R],'unresolved',data['unresolved'],'events',data['events'],flush=True)
 return data
def scattering_weights(S,M,lam):
 sig=scatter_coeff(S,lam);lp=M['K']@np.log(sig)-M['L']@sig
 return (1-M['F0'])*np.exp(lp-M['denom'])/M['N']
def estimate(S,M,lam,params,B=8):
 W0=scattering_weights(S,M,lam);W=W0*np.exp(-M['L']@absorption(lam,*params))
 i=np.minimum(B-1,np.floor(-M['d'][:,2]*B).astype(int));out=np.bincount(i,W,minlength=B)
 ess=W.sum()**2/max(1e-30,W@W)
 return out,ess,max(W0)*M['N']
def check():
 S=Skin();params=[(.2,.35,.8),(2.,1.,.65),(6.,2.2,.25)]
 for mu in [.25,.7,.95]:
  M=make_mis(S,mu,25000)
  for lam in [405,430,480,535,575,645,695]:
   A=trace(S,lam,mu,100000,901);B=trace(S,lam,mu,100000,1101)
   for p in params:
    y=direct_ref(A,lam,p);z=direct_ref(B,lam,p);q,ess,peak=estimate(S,M,lam,p)
    e=lambda x:np.linalg.norm(x-y)/max(1e-20,np.linalg.norm(y))
    print('MIS check',mu,lam,p,'energy ref/estimate',y.sum(),q.sum(),'angular L2 MIS/raw',e(q),e(z),'ESS',ess,'peak scatter weight',peak,'unresolved direct',A['unresolved'],B['unresolved'],flush=True)
if __name__=='__main__':check()
