import numpy as np
from dataclasses import dataclass
from scipy.stats import qmc
from scipy.optimize import nnls,minimize_scalar
from numpy.polynomial.legendre import leggauss
PI=np.pi
@dataclass
class Material:
 rho:float;fraction:float;alpha:tuple;weights:tuple;f0:float=.04
def preset(name):
 if name=='fine':return Material(.055,.20,(.14,.38),(.28,.72))
 if name=='medium':return Material(.13,.28,(.12,.31),(.35,.65))
 if name=='oily':return Material(.15,.34,(.065,.21),(.45,.55))
 if name=='deep':return Material(.25,.35,(.09,.28),(.40,.60))
 if name=='flat':return Material(0.,.28,(.12,.31),(.35,.65))
 if name=='needle':return Material(.20,.34,(.025,.12),(.60,.40))
 raise ValueError(name)
def vec(theta,phi):
 t,p=np.deg2rad([theta,phi]);return np.array([np.sin(t)*np.cos(p),np.sin(t)*np.sin(p),np.cos(t)])
def unit(x):return x/np.maximum(1e-30,np.linalg.norm(x,axis=-1,keepdims=True))
def slope(rho,t):return 6*rho*np.sqrt(np.maximum(0,t))*(1-t)**2
def maxslope(rho):return 6*rho/np.sqrt(5)*(.8**2)
def Dggx(c,a):return np.where(c>0,a*a/(PI*np.maximum(1e-30,(1-c*c+c*c*a*a)**2)),0.)
def smith(c,a):return np.sqrt(1+a*a*np.maximum(0,1-c*c)/np.maximum(1e-30,c*c))
def fres(E,v,h):return E.f0+(1-E.f0)*(1-np.clip(v@h,0,1))**5
def ring_ab(hz,s):
 n=np.sqrt(1+s*s);return hz/n,np.sqrt(np.maximum(0,1-hz*hz))*s/n
def ring_D(hz,s,alpha,dtype=np.float64):
 # Isotropic GGX NDF averaged over full azimuth; conditional a-b>0. Stable factorization.
 z=np.asarray(hz,dtype=dtype);ss=np.asarray(s,dtype=dtype);r=np.asarray(alpha,dtype=dtype)
 a,b=ring_ab(z,ss);k=np.sqrt(np.maximum(0,1-r*r));c=r*r/(1+k)
 # 1-k*x=(1-x)+c*x; a+|b|<=1 on represented geometry modulo rounding.
 am=np.maximum(0,1-a)+c*a;ap=1+k*a
 qa=np.clip(a+np.abs(b),-1,1);qb=np.clip(a-np.abs(b),-1,1)
 dm=(np.maximum(0,1-qa)+c*qa)*(np.maximum(0,1-qb)+c*qb)
 dp=(1+k*qa)*(1+k*qb)
 sm=np.sqrt(dm);sp=np.sqrt(dp)
 val=r*r/(4*PI)*(1/sm+1/sp+am/(dm*sm)+ap/(dp*sp))
 return np.where(a-np.abs(b)>0,val,np.nan)
def slope_nodes(rho,K):
 x,w=leggauss(K);t=(x+1)/2;return slope(rho,t),w/2
def frame(h):
 u=h[:2];n=np.linalg.norm(u)
 if n<1e-14:return np.array([1.,0.]),np.array([0.,1.])
 u=u/n;return u,np.array([-u[1],u[0]])
def sample_normals(rho,K=64,P=256):
 s,w=slope_nodes(rho,K);p=(np.arange(P)+.5)*2*PI/P
 xy=np.stack([s[:,None]*np.cos(p),s[:,None]*np.sin(p)],-1)
 area=np.sqrt(1+s*s);N=np.concatenate([xy,np.ones(xy.shape[:2]+(1,))],-1)/area[:,None,None]
 weights=np.broadcast_to((w*area/P)[:,None],xy.shape[:2])
 return N.reshape(-1,3),weights.ravel(),xy.reshape(-1,2)
def gmix(N,v,l,a):
 cv=N@v;cl=N@l;return np.where((cv>0)&(cl>0),2/(smith(cv,a)+smith(cl,a)),0.)
def spec_ref(E,v,l,N,A):
 h=unit(v+l);scale=fres(E,v,h)/(4*max(1e-12,v[2]));v0=l[2];base=0.;pore=0.
 for a,w in zip(E.alpha,E.weights):
  base+=w*Dggx(h[2],a)*2/(smith(v[2],a)+smith(l[2],a))
  pore+=w*np.sum(A*Dggx(N@h,a)*gmix(N,v,l,a))
 return scale*((1-E.fraction)*base+E.fraction*pore)
def ring_G_bounds(v,l,s,a):
 cv,bv=ring_ab(v[2],s);cl,bl=ring_ab(l[2],s)
 low=2/(smith(cv-bv,a)+smith(cl-bl,a))
 high=2/(smith(np.minimum(1,cv+bv),a)+smith(np.minimum(1,cl+bl),a))
 return low,high,2/(smith(cv,a)+smith(cl,a))
def admitted(E,v,l):return min(v[2]-maxslope(E.rho)*np.linalg.norm(v[:2]),l[2]-maxslope(E.rho)*np.linalg.norm(l[:2]))>0
def ring_est(E,v,l,K=8):
 h=unit(v+l);scale=fres(E,v,h)/(4*max(1e-12,v[2]));s,w=slope_nodes(E.rho,K);A=w*np.sqrt(1+s*s);out=np.zeros(4)
 if not admitted(E,v,l):return np.full(4,np.nan)
 for a,q in zip(E.alpha,E.weights):
  base=Dggx(h[2],a)*2/(smith(v[2],a)+smith(l[2],a));D=ring_D(h[2],s,a);lo,hi,mean=ring_G_bounds(v,l,s,a)
  out+=q*((1-E.fraction)*base+E.fraction*np.sum((A*D)[None,:]*np.stack([mean,.5*(lo+hi),lo,hi]),axis=1))
 return scale*out
def slab_pairs(seed=11,n=256):
 U=qmc.Sobol(4,scramble=True,seed=seed).random_base2(int(np.log2(n)));pairs=[]
 for i,u in enumerate(U):
  tv=np.rad2deg(np.arccos(.08+.92*u[0]));tl=np.rad2deg(np.arccos(.08+.92*u[2]));vp=360*u[1];lp=360*u[3]
  if i%3==0:tl=np.clip(tv+24*(u[2]-.5),0,86);lp=vp+180+35*(u[3]-.5)
  if i%5==0:tv=75+10*u[0]
  pairs.append((vec(tv,vp),vec(tl,lp)))
 return pairs
def ring_validation():
 h=np.cos(np.deg2rad(np.arange(0,89,1)));p=(np.arange(16384)+.5)*2*PI/16384
 for a in [.025,.065,.12,.25,.5,1.]:
  x=[];errors=[];floaterr=[]
  for s in [0,.02,.075,.15,.30,.50]:
   for hz in h:
    c0,b=ring_ab(hz,s)
    if c0-b<=0:continue
    ref=np.mean(Dggx(c0+b*np.cos(p),a));val=ring_D(hz,s,a);v32=ring_D(hz,s,a,np.float32)
    errors.append(abs(ref-val)/max(1e-20,ref));floaterr.append(abs(ref-v32)/max(1e-20,ref))
  print('ring analytic',a,len(errors),'max/mean 64',max(errors),np.mean(errors),'max/mean separately rounded model32',max(floaterr),np.mean(floaterr),flush=True)
def run():
 ring_validation()
 for name in ['fine','medium','oily','deep','flat','needle']:
  E=preset(name);N,A,_=sample_normals(E.rho,96,512);pairs=slab_pairs();ref=[];est={k:[] for k in [4,8,16,32]};ad=[]
  for v,l in pairs:
   if not admitted(E,v,l):continue
   ref.append(spec_ref(E,v,l,N,A));ad.append(min(v[2],l[2]))
   for k in est:est[k].append(ring_est(E,v,l,k))
  R=np.array(ref);print('accepted',name,len(R),'of',len(pairs),flush=True)
  for k,X in est.items():
   X=np.array(X);err=np.linalg.norm(X[:,:2]-R[:,None],axis=0)/np.linalg.norm(R);w=(X[:,3]-X[:,2])/np.maximum(1e-20,R)
   viol=np.sum((R<X[:,2]-1e-10)|(R>X[:,3]+1e-10))
   print('ring radial',name,k,'meanG/midG L2',err,'max rel',np.max(abs(X[:,:2]-R[:,None])/np.maximum(R[:,None],1e-20),0),'width mean/max',np.mean(w),max(w),'sampled bracket violation incl quadrature',viol,'within 2% width',np.mean(w<=.02),flush=True)
if __name__=='__main__':run()
