from spectral import *
def axes(lam,n):
 m,o,d=pigments(lam)
 lo=np.array([.10,.035]);hi=np.array([.10+8*m,.035+2.7*max(o,d)])
 u=np.linspace(0,1,n)**2
 return lo[0]+(hi[0]-lo[0])*u,lo[1]+(hi[1]-lo[1])*u
def log_grid(L,W,ax,ay,deriv=True):
 # Positive finite empirical measure; normalized log flux relative to zero absorption.
 F0=W.sum();aa=np.stack(np.meshgrid(ax,ay,indexing='ij'),-1).reshape(-1,2);Z=[]
 for i in range(0,len(aa),16):
  A=aa[i:i+16];Q=W[:,None]*np.exp(-L@A.T);q=np.maximum(Q.sum(0),1e-300);y=np.log(q/max(1e-300,F0))
  if deriv:
   m=(L.T@Q)/q[None,:];cross=(L[:,0]*L[:,1])@Q/q-m[0]*m[1]
   Z.extend(np.c_[y,-m.T,cross])
  else:Z.extend(y[:,None])
 return np.array(Z).reshape(len(ax),len(ay),4 if deriv else 1),F0
def eval_grid(ax,ay,Q,F0,a,b,packed=True):
 if not (ax[0]<=a<=ax[-1] and ay[0]<=b<=ay[-1]):return np.nan,np.nan,np.nan,np.nan
 i=np.clip(np.searchsorted(ax,a)-1,0,len(ax)-2);j=np.clip(np.searchsorted(ay,b)-1,0,len(ay)-2)
 da=ax[i+1]-ax[i];db=ay[j+1]-ay[j];t=(a-ax[i])/da;u=(b-ay[j])/db
 W=np.outer([1-t,t],[1-u,u]);P=Q[i:i+2,j:j+2]
 y=P[:,:,0];bilin=np.sum(W*y)
 if Q.shape[-1]==1:return F0*np.exp(bilin),np.nan,np.nan,np.nan
 dx=P[:,:,1];dy=P[:,:,2];dxy=P[:,:,3]
 if packed:
  er=(2**-11*np.abs(P)+2**-25)/(1-2**-11)
 else:er=np.zeros_like(P)
 va=np.array([a-ax[i],a-ax[i+1]])[:,None];vb=np.array([b-ay[j],b-ay[j+1]])[None,:]
 lo=np.max(y-er[:,:,0]+dx*va-er[:,:,1]*np.abs(va)+dy*vb-er[:,:,2]*np.abs(vb));hi=np.sum(W*(y+er[:,:,0]))
 # Bicubic Hermite (mixed derivative stored); clamp output in convex gradient/vertex bracket.
 def herm(x):
  return np.array([2*x**3-3*x*x+1,-2*x**3+3*x*x]),np.array([x**3-2*x*x+x,x**3-x*x])
 ht,dt=herm(t);hu,du=herm(u)
 H=ht@y@hu+da*(dt@dx@hu)+db*(ht@dy@du)+da*db*(dt@dxy@du)
 return F0*np.exp(np.clip(H,lo,hi)),F0*np.exp(lo),F0*np.exp(hi),F0*np.exp(bilin)
def exact(L,W,a,b):return W@np.exp(-L@np.array([a,b]))
def run_lut():
 S=Skin();M=make_mis(S,.7,35000);B=6
 ps=qmc.Sobol(3,scramble=True,seed=681).random_base2(5)*np.array([7.9,2.55,.85])+np.array([.1,.15,.1])
 lamvals=[405,435,480,515,545,575,625,695];ib=np.minimum(B-1,np.floor(-M['d'][:,2]*B).astype(int))
 accum={n:[] for n in [4,6,8,12]}
 # Includes wavelength-scattering variation through fixed-wavelength MIS weights; log interval applies at each wavelength only.
 for l in lamvals:
  W0=scattering_weights(S,M,l)
  for b in range(B):
   ids=ib==b;L=M['L'][ids];W=W0[ids];E=np.array([exact(L,W,*absorption(l,*p)) for p in ps])
   F0=W.sum();Sep=np.array([exact(L,W,absorption(l,*p)[0],0.)*exact(L,W,0.,absorption(l,*p)[1])/F0 for p in ps])
   for n in accum:
    ax,ay=axes(l,n);Q,F=log_grid(L,W,ax,ay);P=Q.astype(np.float16).astype(float);assert np.all(np.isfinite(P))
    xx,yy=axes(l,2*n);Z,F=log_grid(L,W,xx,yy,False)
    vals=np.array([eval_grid(ax,ay,P,F,*absorption(l,*p),True) for p in ps]);direct=np.array([eval_grid(xx,yy,Z,F,*absorption(l,*p),False)[0] for p in ps])
    y,lo,hi,lin=vals.T;vi=np.sum((E<lo-1e-12)|(E>hi+1e-12));accept=np.log(np.maximum(1e-300,hi)/np.maximum(1e-300,lo))<=np.log1p(.02)
    e=[np.linalg.norm(q-E)/max(1e-20,np.linalg.norm(E)) for q in [y,lin,direct,Sep]]
    worst=[max(abs(q-E)/np.maximum(1e-15,E)) for q in [y,lin,direct,Sep]]
    accum[n].append([*e,*worst,vi,accept.sum(),np.max((hi-lo)/np.maximum(1e-15,E))])
    print('pigment LUT',l,b,n,'L2 Hermite/bilin/direct equal bytes/separable',np.round(e,6),'max',np.round(worst,5),'violations',vi,'2% robust admits',accept.sum(),'of',len(ps),flush=True)
 for n,v in accum.items():
  V=np.array(v);print('pigment total',n,'mean',V.mean(0),'max',V.max(0),'violations',V[:,-3].sum(),'accept',V[:,-2].sum(),'of',len(V)*len(ps),'table bytes per angle per wavelength',n*n*4*2+4,flush=True)
if __name__=='__main__':run_lut()
