from model import *
def gauss_radau(x):
 if len(x)==0:return np.zeros(2),np.zeros(2),np.zeros(2),np.zeros(2)
 lo,hi=float(x.min()),float(x.max());span=hi-lo
 if span<1e-13:return np.array([lo,lo]),np.array([len(x),0.]),np.array([lo,lo]),np.array([len(x),0.])
 y=(x-lo)/span;mu=y.mean();v=np.mean((y-mu)**2);m3=np.mean((y-mu)**3)
 if v<1e-26 or mu<1e-15:
  a=lo+span*mu;return np.array([a,a]),np.array([len(x),0.]),np.array([a,a]),np.array([len(x),0.])
 J=np.array([[mu,np.sqrt(v)],[np.sqrt(v),mu+m3/v]])
 n,Q=np.linalg.eigh(J);w=Q[0,:]**2*len(x)
 r=mu+v/mu;u=mu/r;rn=np.array([0,r]);rw=np.array([1-u,u])*len(x)
 return lo+span*n,w,lo+span*rn,rw
def compress(x,k):
 parts=np.array_split(np.sort(x),k);return tuple(np.concatenate(c) for c in zip(*(gauss_radau(p) for p in parts)))
def bounds(c,sig):
 n,w,r,q=c;return np.exp(-np.outer(sig,n))@w,np.exp(-np.outer(sig,r))@q
def quant_groups(x,k):
 P=np.array_split(np.sort(x),k)
 return np.array([p.mean() if len(p) else 0 for p in P]),np.array([len(p) for p in P])
def exact(x,s):return np.exp(-np.outer(s,x)).sum(axis=1)
def xbins(R,A=36,P=1,B=None):
 da,L,o,I,last,d,trunc,bad,w,escaped=R;ab=np.floor(da/(2*PI)*A).astype(int)%A
 if P>1:
  side=np.column_stack((-np.sin(da),np.cos(da)));pos=np.sum(last[:,:2]*side,axis=1);rad=np.max(np.linalg.norm(B.centers,axis=1))+2
  pb=np.clip(np.floor((pos/rad+1)*.5*P).astype(int),0,P-1)
 else:pb=np.zeros(len(da),int)
 return [[L[(ab==a)&(pb==p)&(o>0)&escaped] for p in range(P)] for a in range(A)],ab,pb
def tablookup(x,sig,n):
 ss=np.expm1(np.linspace(0,np.log1p(40),n))/10;v=exact(x,ss)
 if len(x)==0:return np.zeros_like(sig)
 return np.exp(np.interp(sig,ss,np.log(np.maximum(v,1e-300))))
def test_quad():
 sig=np.unique(np.r_[0,np.geomspace(.001,4,67),.035,.065,.12,.32,.7,1.6,2.8]);allres={k:[] for k in [1,2,4,8]}
 for kind in ['sparse','medium','dense','elliptic','gaps']:
  B=bundle(kind)
  for a,t in [(0,0),(35,0),(90,0),(0,65),(35,80)]:
   R=trace(B,a,t,40000,seed=412);G,ab,pb=xbins(R,36,1,B);G=sum(G,[])
   E=np.array([exact(x,sig) for x in G]);print('trace',kind,a,t,'count/multi/trunc/bad',np.sum(R[2]>0),np.sum(R[2]>=2),R[6],R[7],flush=True)
   for k in [1,2,4,8]:
    LR=[bounds(compress(x,k),sig) for x in G];lo,hi=tuple(np.array(y) for y in zip(*LR));mid=.5*(lo+hi)
    means=np.array([np.exp(-np.outer(sig,quant_groups(x,2*k)[0]))@quant_groups(x,2*k)[1] for x in G])
    tabs=np.array([tablookup(x,sig,max(4,4*k)) for x in G]);tabs2=np.array([tablookup(x,sig,max(4,8*k)) for x in G])
    scale=np.maximum(E,1e-3*np.max(E,axis=0))
    errs=[np.linalg.norm(x-E)/np.linalg.norm(E) for x in [lo,mid,means,tabs,tabs2]]
    worst=[np.max(np.abs(x-E)/np.maximum(1e-8,scale)) for x in [lo,mid,means,tabs,tabs2]]
    violations=np.sum((E<lo-2e-8)|(E>hi+2e-8));cert=np.max((hi-lo)/np.maximum(1e-8,scale))
    allres[k].append([*errs,*worst,violations,cert]);print('quadrature',kind,a,t,k,'L2 Gaussian/mid/mean4k/tab4k/tab8k',np.round(errs,6),'worst',np.round(worst,4),'bound violations',violations,'max width rel',round(cert,4),flush=True)
 for k,l in allres.items():print('all',k,'mean',np.mean(l,axis=0),'max',np.max(l,axis=0),flush=True)
if __name__=='__main__':test_quad()
