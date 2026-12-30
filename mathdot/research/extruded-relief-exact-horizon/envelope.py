import numpy as np
# self-contained lower-envelope proof fixture
N=64; xk=np.arange(N)/N
profiles={
 'sine':.085*np.sin(2*np.pi*xk),
 'ribbed':.07*np.sin(6*np.pi*xk)+.015*np.cos(2*np.pi*xk),
 'saw':.095*(2*xk-1),
 'double':.06*np.cos(2*np.pi*xk)-.025*np.cos(8*np.pi*xk),
 'pits':-.15*np.exp(-((xk-.32)/.065)**2)-.115*np.exp(-((xk-.78)/.11)**2),
 'ridge':.15*np.exp(-((xk-.30)/.06)**2)+.075*np.exp(-((xk-.68)/.10)**2),
 'flat':np.zeros(N)
}
rng=np.random.default_rng(953)
for k in range(30):
 h=np.zeros(N)
 for j in range(1,9):
  h+=rng.normal(0,.06/j)*np.cos(2*np.pi*j*xk+rng.uniform(0,2*np.pi))
 profiles['random'+str(k)]=h
def prepare(h,i,side):
 dh=h[(i+1)%N]-h[i];m=side*N*dh
 d=np.arange(2,N+1) if side==1 else -np.arange(1,N)
 A=N*(h[(i+d)%N]-h[i]-dh*d)
 # exact represented FP64 convention in this fixture; tiny residuals dealt by positive test
 yes=A>0
 A=A[yes];d=d[yes]
 lines=sorted(zip(-side/A,side*d/A,d,A),key=lambda l:(-l[0],l[1]))
 hull=[];starts=[]
 for a,b,j,z in lines:
  if hull and a==hull[-1][0]:continue
  p=-np.inf
  while hull:
   oa,ob,_,_=hull[-1];p=(b-ob)/(oa-a)
   if p>starts[-1]:break
   hull.pop();starts.pop()
  if not hull:p=-np.inf
  hull.append((a,b,j,z));starts.append(p)
 if not hull:return m,np.array([]),np.array([]),np.array([])
 ss=np.asarray(starts);hu=np.array(hull);end=np.r_[ss[1:],np.inf]
 use=(ss<1)&(end>0)
 return m,np.maximum(ss[use],0),hu[use,2],hu[use,3]
def run(h,i,side,t,quant=False):
 m,s,j,A=prepare(h,i,side)
 if not len(s):return np.full(len(t),max(0,m)),len(s)
 if quant:
  # nearest FP16 switch times and coefficient; not a certified rounding path
  s=s.astype(np.float16).astype(float);A=A.astype(np.float16).astype(float);m=float(np.float16(m))
 ix=np.maximum(0,np.searchsorted(s,t,side='right')-1)
 return np.maximum(0,m+A[ix]/(side*(j[ix]-t))),len(s)
t=np.linspace(.0001,.9999,320)
nt=0;bad=0;maxerr=0;maxhalf=0;pieces=[];qmean=[];quantfails=0;maxratio=0
for name,h in profiles.items():
 b=0;n=0
 for i in range(N):
  for side in [1,-1]:
   z=h[i]+(h[(i+1)%N]-h[i])*t
   d=np.arange(1,N+1) if side==1 else -np.arange(N)
   v=(h[(i+d)%N]-z[:,None])*N/(side*(d-t[:,None]))
   exact=np.maximum(0,v.max(1))
   got,p=run(h,i,side,t);fg,_=run(h,i,side,t,True)
   e=np.max(np.abs(got-exact));maxerr=max(e,maxerr);bad+=np.count_nonzero(np.abs(got-exact)>2e-10)
   he=np.abs(fg-exact)
   mm,ss,jj,AA=prepare(h,i,side)
   mb=abs(float(np.float16(mm))-mm)
   if len(ss):
    denom=np.minimum(abs(jj),abs(jj-1))
    L=np.max(AA/(denom*denom))
    es=np.max(np.abs(ss.astype(np.float16).astype(float)-ss))
    ea=np.max(np.abs(AA.astype(np.float16).astype(float)-AA)/denom)
    bound=mb+ea+2*L*es
   else:bound=mb
   quantfails+=np.count_nonzero(he>bound+2e-10)
   if bound>2e-10:maxratio=max(maxratio,he.max()/bound)
   maxhalf=max(maxhalf,he.max());qmean.append(he.mean());pieces.append(p);nt+=len(t);n+=p;b+=p>1
 print(name,'active pieces',n,'multi-piece segments',b)
print('queries',nt,'max F64 discrepancy',maxerr,'fail',bad,'half worst slope',maxhalf,'half mean',np.mean(qmean),'pieces histogram',np.unique(pieces,return_counts=True))
print('quant certificate fails',quantfails,'max observed error/bound',maxratio)
