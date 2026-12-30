import numpy as np
rng=np.random.default_rng(109)
t=np.linspace(-1.55,1.55,421)
v=np.repeat(np.array([0,.25,.55,.85,1.15,1.38]),len(t));l=np.tile(t,6)
nv=np.cos(v);nl=np.cos(l);nh=np.cos((v+l)/2);lh=np.cos((l-v)/2);f=.04+.96*(1-lh)**5
def brdf(g):
 a=np.exp(2*np.asarray(g)[...,None]);D=(a/(1-nh**2+nh**2*a*a))**2/np.pi
 V=.5/(2*nl*nv+(nl+nv-2*nl*nv)*a)
 return D*V*f*nl
def err(y,z):return np.linalg.norm(y-z)/np.linalg.norm(y)
def meta(q,lab,w,cent,h):
 p=np.bincount(lab,weights=w,minlength=2);m=np.bincount(lab,weights=w*(q-cent[lab])/h,minlength=2)
 return np.r_[p,m]
rows=[]
for h in [.003,.015,.03,.05,.10,.25]:
 for k in range(100):
  cent=np.array([rng.uniform(np.log(.13),np.log(.35)),rng.uniform(np.log(.48),np.log(.78))])
  # eight independently generated mip cells: different class populations and within-band distributions
  A=[];Q=[];L=[];W=[]
  for j in range(8):
   lab=(rng.random(64)>10**rng.uniform(-2.5,-.01)).astype(int)
   q=cent[lab]+h*rng.uniform(-1,1,64)
   w=rng.dirichlet(np.ones(64))
   A.append(meta(q,lab,w,cent,h));Q.extend(q);L.extend(lab);W.append(w)
  s=rng.uniform(0,1,3) # explicit trilinear
  coef=np.array([np.prod(np.where([(i>>0)&1,(i>>1)&1,(i>>2)&1],s,1-s)) for i in range(8)])
  w=np.concatenate([c*a for c,a in zip(coef,W)]);q=np.array(Q);lab=np.array(L)
  exact=w@brdf(q);m=coef@np.array(A);mh=coef@np.array(A).astype(np.float16).astype(float)
  p=m[:2];mu=cent+h*m[2:]/np.maximum(p,1e-30)
  ph=mh[:2];muh=cent+h*np.clip(mh[2:]/np.maximum(ph,1e-30),-1,1);ph=ph/ph.sum()
  got=ph@brdf(muh);ref=p@brdf(mu)
  # rigorous relative bound for exact class-mean quadrature (relative to approximation)
  lo=cent-h;hi=cent+h;var=np.maximum(0,(mu-lo)*(hi-mu));r=np.maximum(mu-lo,hi-mu)
  B=18*np.exp(6*r)*var;bounds=(p[:,None]*brdf(mu)*B[:,None]).sum(0)
  ratio=np.max(np.abs(exact-ref)/np.maximum(bounds,1e-300))
  # pack observed error exact audit, not a source-known runtime bound
  pack=np.max(np.abs(got-ref)/np.maximum(ref,1e-30));global_b=18*np.exp(12*h)*h*h
  point=np.max(np.abs(ref-exact)/np.maximum(ref,1e-30))
  rows.append((h,err(exact,brdf(np.log(w@np.exp(q)))),err(exact,ref),err(exact,got),ratio,pack,point,global_b))
for h in [.003,.015,.03,.05,.1,.25]:
 a=np.array([r for r in rows if r[0]==h]);print(h,'native,exact,packed L2 avg%',np.round(a[:,1:4].mean(0)*100,5),'max%',np.round(a[:,1:4].max(0)*100,5),'max bound ratio,packpoint%,exactpoint%,globalbound%',a[:,4].max(),np.round(100*a[:,5:].max(0),5))
