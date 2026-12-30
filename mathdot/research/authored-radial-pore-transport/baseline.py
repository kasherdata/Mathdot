from lut import *
from scipy.optimize import least_squares
def design(E,pairs):
 v=np.array([p[0] for p in pairs]);l=np.array([p[1] for p in pairs]);h=unit(v+l)
 scale=(E.f0+(1-E.f0)*(1-np.clip(np.sum(v*h,axis=1),0,1))**5)/(4*np.maximum(1e-20,v[:,2]))
 return v[:,2],l[:,2],h[:,2],scale
def multi(D,aa,ww):
 v,l,h,c=D;aa=np.asarray(aa);ww=np.asarray(ww)
 return c*np.sum(Dggx(h[:,None],aa[None,:])*2/(smith(v[:,None],aa[None,:])+smith(l[:,None],aa[None,:]))*ww[None,:],axis=1)
def optimize(E,pairs,ref,K):
 D=design(E,pairs);scale=np.maximum(ref,np.percentile(ref,25))
 def decode(x):
  aa=np.exp(x[:K]);z=x[K:];z=z-z.max();w=np.exp(z);return aa,w/w.sum()
 def residual(x):
  a,w=decode(x);P=multi(D,a,w);return np.r_[(P-ref)/scale/np.sqrt(len(ref)),(P-ref)/max(1e-20,np.linalg.norm(ref))]
 rng=np.random.default_rng(170+K);starts=[]
 starts.append(np.r_[np.log(np.geomspace(min(E.alpha),max(E.alpha),K)),np.zeros(K)])
 starts.append(np.r_[np.log(np.r_[E.alpha,np.geomspace(.05,.75,max(0,K-2))][:K]),np.r_[np.log(E.weights),np.full(max(0,K-2),-5.)][:K]])
 for j in range(8):starts.append(np.r_[np.sort(rng.uniform(np.log(.025),np.log(.9),K)),rng.uniform(-1,1,K)])
 best=None
 for x in starts:
  res=least_squares(residual,x,bounds=(np.r_[np.full(K,np.log(.012)),np.full(K,-18)],np.r_[np.zeros(K),np.full(K,18)]),max_nfev=800,ftol=1e-10,xtol=1e-10,gtol=1e-10)
  score=np.linalg.norm(res.fun)
  if best is None or score<best[0]:best=(score,*decode(res.x))
 return best
def mass_only(E,v,l,tab):
 if not admitted(E,v,l):return np.nan
 h=unit(v+l);th,M,_=tab;Y=interp(th,M,np.rad2deg(np.arccos(np.clip(h[2],0,1))))
 scale=fres(E,v,h)/(4*v[2]);return scale*sum(w*((1-E.fraction)*Dggx(h[2],a)+E.fraction*Y[j,0])*2/(smith(v[2],a)+smith(l[2],a)) for j,(a,w) in enumerate(zip(E.alpha,E.weights)))
def run_strong():
 for name in ['fine','medium','oily','deep','flat','needle']:
  E=preset(name);N,A,_=sample_normals(E.rho,96,512)
  train=slab_pairs(5,128)
  for tv in [0,15,30,45,60,75]:
   for th in [0,1,3,6,12,20,35,50]:
    # light angle symmetric shifted from exact macro reflection; dense near peak.
    lv=vec(np.clip(tv+2*th,0,85),180);train.append((vec(tv,0),lv))
  train=[(v,l) for v,l in train if admitted(E,v,l)];R0=np.array([spec_ref(E,v,l,N,A) for v,l in train])
  fits={k:optimize(E,train,R0,k) for k in [2,3,4]}
  tab=bake(E,2,2.,True);tabf=bake(E,2,.5,True)
  pairs=[(v,l) for v,l in slab_pairs(11,256) if admitted(E,v,l)]
  R=np.array([spec_ref(E,v,l,N,A) for v,l in pairs]);D=design(E,pairs)
  predictions={'mass2deg':np.array([mass_only(E,v,l,tab) for v,l in pairs]),'mass.5deg':np.array([mass_only(E,v,l,tabf) for v,l in pairs]),'pairs2deg':np.array([eval_bake(E,v,l,tab,2) for v,l in pairs]),'pairs.5deg':np.array([eval_bake(E,v,l,tabf,2) for v,l in pairs])}
  for k,(e,a,w) in fits.items():predictions['optimized'+str(k)]=multi(D,a,w);print('strong fitted',name,k,e,a,w,flush=True)
  for key,P in predictions.items():print('strong heldout',name,key,'L2',np.linalg.norm(P-R)/np.linalg.norm(R),'mean/max relative',np.mean(abs(P-R)/np.maximum(1e-20,R)),max(abs(P-R)/np.maximum(1e-20,R)),flush=True)
if __name__=='__main__':run_strong()
