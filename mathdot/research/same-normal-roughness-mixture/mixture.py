import numpy as np
from scipy.optimize import minimize_scalar
rng=np.random.default_rng(471)
rlo=.12; span=np.log(1/rlo)
def rr(x):return rlo*np.exp(span*x)
def xx(r):return np.log(r/rlo)/span
# angles from hemispherical light grids, plus highlight sweep near exact mirror
V=np.array([0,.25,.55,.85,1.15,1.38])
t=np.linspace(-1.55,1.55,421)
v=np.repeat(V,len(t)); l=np.tile(t,len(V))
nv=np.cos(v); nl=np.cos(l); nh=np.cos((v+l)/2); lh=np.cos((l-v)/2)
f=.04+.96*(1-lh)**5
def brdf(r):
 a=np.asarray(r)[...,None]**2
 D=(a/(1-nh**2+nh**2*a*a))**2/np.pi
 G=.5/(2*nl*nv+(nl+nv-2*nl*nv)*a)
 return D*G*f*nl
def moment(x,w):return np.array([w@x,w@(x*x),w@(x*x*x)])
def nodes(m,eps=1e-10):
 u,q,c=m; var=q-u*u
 if var<=eps:return np.array([np.clip(u,0,1)]),np.array([1.]),False
 j=(c-2*u*q+u*u*u)/var
 a=np.sqrt(var); delta=np.hypot(j-u,2*a)
 z=np.array([(u+j-delta)/2,(u+j+delta)/2]); p=(z[1]-u)/delta
 if not (np.all(np.isfinite(z)) and z[0]>=0 and z[1]<=1 and 0<=p<=1):return np.array([np.clip(u,0,1)]),np.array([1.]),False
 return z,np.array([p,1-p]),True
def mix(x,w):return w@brdf(rr(x))
def err(y,a):return np.linalg.norm(y-a)/np.linalg.norm(y)
def hat(x,w,K=4):
 k=np.clip(x*(K-1),0,K-1); i=np.minimum(k.astype(int),K-2); f=k-i
 p=np.bincount(i,weights=w*(1-f),minlength=K)+np.bincount(i+1,weights=w*f,minlength=K)
 return np.linspace(0,1,K),p
def band(x,w):
 k=x<.5; p=w[k].sum()
 if p<1e-12 or p>1-1e-12:return np.array([w@x]),np.array([1.])
 return np.array([w[k]@x[k]/p,w[~k]@x[~k]/(1-p)]),np.array([p,1-p])
groups=['binary','narrow','two_cluster','broad','three_cluster','rare_gloss']
results={g:[] for g in groups}; halfbad={g:0 for g in groups}
for g in groups:
 for j in range(100):
  if g=='binary':x=rng.uniform(.02,.98,2);w=rng.dirichlet([1,1])
  elif g=='narrow':x=np.clip(rng.normal(rng.uniform(.1,.9),rng.uniform(.005,.06),64),.01,.99);w=np.full(64,1/64)
  elif g=='two_cluster':
   u=rng.uniform(.03,.97,2);x=np.clip(np.concatenate([rng.normal(u[0],.02,32),rng.normal(u[1],.02,32)]),.01,.99);p=rng.uniform(.05,.95);w=np.array([p/32]*32+[(1-p)/32]*32)
  elif g=='broad':x=rng.beta(rng.uniform(.6,3),rng.uniform(.6,3),64);w=np.full(64,1/64)
  elif g=='three_cluster':x=np.clip(np.concatenate([rng.normal(u,.025,24) for u in rng.uniform(.05,.95,3)]),.01,.99);w=np.repeat(rng.dirichlet([1,1,1])/24,24)
  else:x=np.r_[rng.uniform(.01,.15),rng.uniform(.55,.95)];p=10**rng.uniform(-3,-1);w=np.array([p,1-p])
  y=mix(x,w);r=rr(x);m=moment(x,w)
  z,p,ok=nodes(m);zh,ph,okh=nodes(m.astype(np.float16).astype(float),1e-6);halfbad[g]+=not okh
  b,bw=band(x,w);h,hw=hat(x,w)
  best=minimize_scalar(lambda x:err(y,brdf(rr(x))),bounds=(0,1),method='bounded',options={'xatol':1e-8}).fun
  results[g].append([err(y,brdf(w@r)),err(y,brdf(np.sqrt(w@(r*r)))),err(y,brdf((w@(r**4))**.25)),err(y,brdf(rr(w@x))),best,err(y,mix(z,p)),err(y,mix(zh,ph)),err(y,mix(b,bw)),err(y,mix(h,hw))])
for g,a in results.items():
 a=np.array(a);print(g,'avg %',np.round(100*a.mean(0),4),'max %',np.round(100*a.max(0),3),'half refuse',halfbad[g])
