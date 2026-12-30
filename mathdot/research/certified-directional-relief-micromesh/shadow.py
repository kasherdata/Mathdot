from probe import *
from pack import best_knots,cert_packed
def evalz(kx,ky,Z,p):
 i=np.minimum(np.searchsorted(kx,p[:,0]*N,side='right')-1,len(kx)-2)
 j=np.minimum(np.searchsorted(ky,p[:,1]*N,side='right')-1,len(ky)-2)
 u=(p[:,0]*N-kx[i])/(kx[i+1]-kx[i]);v=(p[:,1]*N-ky[j])/(ky[j+1]-ky[j])
 A=Z[i,j];B=Z[i+1,j];C=Z[i,j+1];D=Z[i+1,j+1]
 return np.where(u>=v,A+(B-A)*u+(D-B)*v,A+(D-C)*u+(C-A)*v)
def margins(h):
 step=.1/(2*N);out=[]
 for a in [h,h.T,h[::-1],h[:,::-1].T]:
  ht=a+step*np.arange(a.shape[0])[:,None]
  ex=np.concatenate([np.full((1,a.shape[1]),-np.inf),np.maximum.accumulate(ht,axis=0)[:-1]],axis=0)
  out.append(ex-ht)
 return np.stack(out)
for case,seed,h in cases():
 rg=grad_src(h).reshape(-1,2);nref=normal(rg);g,q=profiles(h);hr=ref_eval(h,highp)
 for budget in [128,512,2048]:
  kx,ky=best_knots(h,budget)
  Z=(g[kx].astype(np.float16).astype(np.float32)[:,None]+q[ky].astype(np.float16).astype(np.float32)[None,:]).astype(np.float64)
  e,n=cert_packed(h,kx,ky,Z,nref)
  ar=evalz(kx,ky,Z,highp).reshape(2*N+1,2*N+1);rr=hr.reshape(ar.shape)
  rm=margins(rr);am=margins(ar)
  cert=np.abs(rm)>2*e+1e-12
  bad=(rm>1e-9)!=(am>1e-9)
  # stable classification exact excluding epsilon borderline; threshold tiny relative to e.
  assert np.sum(bad&cert)==0
  sil=max(np.max(np.abs(f(ar,axis=ax)-f(rr,axis=ax))) for f in [np.max,np.min] for ax in [0,1])
  assert sil<=e+1e-12
  flat=np.zeros_like(rr)
  flatsil=max(np.max(np.abs(f(flat,axis=ax)-f(rr,axis=ax))) for f in [np.max,np.min] for ax in [0,1])
  print(json.dumps(dict(case=case,seed=seed,budget=budget,silhouette=float(sil),flat_silhouette=float(flatsil),shadow_mismatch=float(np.mean(bad)),stable_shadow_fraction=float(np.mean(cert)),stable_shadow_errors=int(np.sum(bad&cert)))),flush=True)

