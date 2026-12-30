from quad import *
def log_mom(x,s,zero=False):
 if not len(x):return np.zeros(len(s)),np.zeros(len(s))
 z=-np.outer(s,x);m=z.max(1);w=np.exp(z-m[:,None]);a=w.sum(1)
 return m+np.log(a/len(x)),-(w@x)/a
def interval_lut(x,ss,s,split=True,pack=False,monotone=False):
 n0=np.sum(x==0) if split else 0; xx=x[x>0] if split else x
 mass=len(xx)
 if not mass:return np.full_like(s,n0),np.full_like(s,n0),np.full_like(s,n0)
 y,d=log_mom(xx,ss)
 if pack:
  y=y.astype(np.float16).astype(float);d=d.astype(np.float16).astype(float)
  u=2**-11;tiny=2**-25;ey=(u*np.abs(y)+tiny)/(1-u);ed=(u*np.abs(d)+tiny)/(1-u)
 else:ey=np.zeros(len(y));ed=np.zeros(len(d))
 i=np.clip(np.searchsorted(ss,s,side='right')-1,0,len(ss)-2);j=i+1
 h=ss[j]-ss[i];a=(s-ss[i])/h;ds=s-ss[i];dt=ss[j]-s
 upper=(1-a)*(y[i]+ey[i])+a*(y[j]+ey[j])
 lower=np.maximum(y[i]-ey[i]+ds*(d[i]-ed[i]),y[j]-ey[j]-dt*(d[j]+ed[j]))
 di=d[i];dj=d[j]
 if monotone:
  sec=np.minimum(0,(y[j]-y[i])/h);di=np.minimum(0,di);dj=np.minimum(0,dj)
  sc=np.minimum(1,3*np.abs(sec)/np.maximum(1e-30,np.abs(di)+np.abs(dj)));di*=sc;dj*=sc
 z=(2*a**3-3*a*a+1)*y[i]+(a**3-2*a*a+a)*h*di+(-2*a**3+3*a*a)*y[j]+(a**3-a*a)*h*dj
 return n0+mass*np.exp(lower),n0+mass*np.exp(upper),n0+mass*np.exp(np.clip(z,lower,upper))
def run_lut():
 sig=np.unique(np.r_[0,np.geomspace(.0001,4,97),.035,.065,.12,.32,.7,1.6,2.8]);allres={k:[] for k in [4,8,16]}
 for kind in ['sparse','medium','dense','elliptic','gaps']:
  B=bundle(kind)
  for a,t in [(0,0),(35,0),(90,0),(0,65),(35,80)]:
   R=trace(B,a,t,30000,seed=412);G,ab,pb=xbins(R,36,1,B);G=sum(G,[])
   E=np.array([exact(x,sig) for x in G]);scale=np.maximum(E,1e-3*np.max(E,axis=0))
   for k in [4,8,16]:
    ss=np.expm1(np.linspace(0,np.log1p(40),k))/10
    q=[interval_lut(x,ss,sig,True,True) for x in G];L,U,H=tuple(np.array(z) for z in zip(*q))
    c=[interval_lut(x,ss,sig,False,False) for x in G];l,u,h=tuple(np.array(z) for z in zip(*c))
    tab=np.array([tablookup(x,sig,2*k) for x in G]);split_tab=np.array([np.sum(x==0)+tablookup(x[x>0],sig,2*k) for x in G])
    err=[np.linalg.norm(x-E)/np.linalg.norm(E) for x in [H,.5*(L+U),h,tab,split_tab]]
    worst=[np.max(np.abs(x-E)/np.maximum(1e-8,scale)) for x in [H,.5*(L+U),h,tab,split_tab]]
    vio=np.sum((E<L-1e-8)|(E>U+1e-8));admit=np.mean((U-L)<=.01*np.maximum(1e-8,scale));maxwidth=np.max((U-L)/np.maximum(1e-8,scale))
    allres[k].append([*err,*worst,vio,admit,maxwidth])
    print('lut',kind,a,t,k,'L2 splitpacked/Hmid/fullH/direct/directsplit',np.round(err,6),'worst',np.round(worst,5),'violations',vio,'1% admits',round(admit,5),'maxwidth',round(maxwidth,5),flush=True)
 for k,l in allres.items():print('all',k,'mean',np.mean(l,axis=0),'max',np.max(l,axis=0),'min',np.min(l,axis=0),flush=True)
def run_mon():
 sig=np.linspace(0,4,601)
 for kind in ['medium','elliptic','dense']:
  B=bundle(kind)
  for a,t in [(0,0),(35,80)]:
   R=trace(B,a,t,30000,seed=412);G,ab,pb=xbins(R,36,1,B);G=sum(G,[]);E=np.array([exact(x,sig) for x in G]);ss=np.expm1(np.linspace(0,np.log1p(40),8))/10
   L,U,H=tuple(np.array(z) for z in zip(*(interval_lut(x,ss,sig,True,True,True) for x in G)))
   print(kind,a,t,'L2',np.linalg.norm(H-E)/np.linalg.norm(E),'monotone increases',np.sum(np.diff(H,axis=1)>1e-9),'max increase',np.max(np.diff(H,axis=1)),'violation',np.sum((E<L-1e-8)|(E>U+1e-8)),flush=True)
if __name__=='__main__':run_lut();run_mon()
