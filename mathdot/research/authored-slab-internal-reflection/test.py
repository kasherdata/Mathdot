import math,random,numpy as np,time
# 2D periodic linear-radiance bilinear backdrop. Coordinates measured in texel-center units.
def sample(tex,p):
 x,y=p;ix=math.floor(x);iy=math.floor(y);u=x-ix;v=y-iy;n,m=tex.shape[:2]
 return (tex[iy%n,ix%m]*(1-u)+tex[iy%n,(ix+1)%m]*u)*(1-v)+(tex[(iy+1)%n,ix%m]*(1-u)+tex[(iy+1)%n,(ix+1)%m]*u)*v
def fresnel(mu,eta):
 # eta inside/outside, ordinary air to slab; symmetric nonabsorbing interfaces; A loss only in propagation
 mt2=1-(1-mu*mu)/(eta*eta)
 if mt2<=0:return None
 mt=math.sqrt(mt2)
 return ((mu-eta*mt)/(mu+eta*mt))**2,((eta*mu-mt)/(eta*mu+mt))**2,mt
def moments(n,q):
 # doubling and concatenation of finite geometric sums for 0..n-1, including shifted moments
 def join(a,b):
  i,p,s0,s1,s2=a;j,r,t0,t1,t2=b
  return i+j,p*r,s0+p*t0,s1+p*(t1+i*t0),s2+p*(t2+2*i*t1+i*i*t0)
 a=(0,1.,0.,0.,0.);b=(1,q,1.,0.,0.)
 while n:
  if n&1:a=join(a,b)
  n>>=1
  if n:b=join(b,b)
 return a[2:]
def pos(base,h,k):return base[0]+h[0]*k,base[1]+h[1]*k
def cell(p):return tuple(math.floor(x) for x in p)
def groups(base,h,N):
 k=0
 while k<N:
  c=cell(pos(base,h,k));lo,hi=k+1,N
  # first different cell via binary search; monotonic each coordinate
  while lo<hi:
   mid=(lo+hi)//2
   if cell(pos(base,h,mid))==c:lo=mid+1
   else:hi=mid
  m=lo-k
  assert m>0 and cell(pos(base,h,k+m-1))==c
  if k+m<N:assert cell(pos(base,h,k+m))!=c
  yield k,m
  k+=m
def nodes(n,q,linear):
 if n<=2:return [(float(k),q**k) for k in range(n)]
 s0,s1,s2=moments(n,q);mean=s1/s0;var=max(0.,s2/s0-mean*mean)
 if linear or var<1e-25:return [(mean,s0)]
 # endpoint 0 and b=mu+var/mu. Positive weights; b<=n-1 by E[X^2] <= (n-1)E[X].
 if mean<=0:return [(0.,s0)]
 b=min(n-1.,s2/s1)
 if b<=0:return [(0.,s0)]
 w=mean/b
 assert 0<=w<=1+1e-12
 return [(0.,s0*(1-w)),(b,s0*w)]
def truncation(T,q,eps):
 if T<=eps:return 0
 if q<=0:return 1
 if q>=1:return None
 n=max(1,math.ceil(math.log(eps/T)/math.log(q)))
 while T*q**n>eps:n+=1
 return n
def direct(tex,base,h,W,Q,N):
 # common samples across two polarizations, each path starts same pixel
 ans=np.zeros(tex.shape[-1]);cost=max(N)
 for k in range(cost):
  wt=.5*sum(w*q**k for w,q,n in zip(W,Q,N) if k<n)
  ans+=wt*sample(tex,pos(base,h,k))
 return ans,cost
def grouped(tex,base,h,W,Q,N):
 ans=np.zeros(tex.shape[-1]);points={}
 for w,q,n in zip(W,Q,N):
  for k,m in groups(base,h,n):
   v=nodes(m,q,h[0]==0 or h[1]==0)
   for a,b in v:
    key=k+a
    points[key]=points.get(key,0)+.5*w*q**k*b
 for k,w in points.items():ans+=w*sample(tex,pos(base,h,k))
 return ans,len(points)
def params(mu,eta,tau,kind):
 V=fresnel(mu,eta)
 if V is None:return
 rs,rp,mt=V;A=math.exp(-tau/mt)
 Q=[(r*A)**2 for r in (rs,rp)]
 W=[(1-r)**2*A*(r*A if kind=='reflect' else 1) for r in (rs,rp)]
 # reflected internal first pass includes r*A², transmitted first (1-r)²*A
 T=[w/(1-q) if q<1 else 0 for w,q in zip(W,Q)]
 return W,Q,T,mt,[rs,rp]
def mktex():
 rng=np.random.default_rng(1183);x,y=np.meshgrid(np.arange(64),np.arange(64))
 return np.stack([np.ones_like(x),.5+.4*np.sin(x*.3+y*.1),.5+.45*np.sin(x*2+y*2.1),((x//3+y//4)%2).astype(float),rng.random(x.shape)],axis=-1)
def main():
 rng=random.Random(7587);tex=mktex();classes=['ordinary','grazing','thin','thick','axial'];eps=1e-5
 for cl in classes:
  stats=dict(cases=0,group_win=0,shared_direct=0,hybrid=0,maxerr=0.,max_tail=0.,maxcost=0,cap=0,single_error=0.,centroid_error=0.,under8=0,over8=0,max_single=0.)
  for j in range(480):
   mu=10**rng.uniform(-4,-.25) if cl in ('grazing','thin') else rng.uniform(.05,1)
   eta=rng.uniform(1.05,2.8);tau=10**rng.uniform(-7,-.1) if j%3 else rng.uniform(.001,1)
   # thickness converted to projected displacement in texels, not inferred from screen depth.
   scale=10**rng.uniform(-3,-.5) if cl=='thin' else 10**rng.uniform(-1,1.5) if cl=='thick' else 10**rng.uniform(-2,1)
   for kind in ['transmit','reflect']:
    W,Q,T,mt,R=params(mu,eta,tau,kind)
    beta=scale*math.sqrt(max(0.,1-mt*mt))/mt;ang=rng.uniform(0,2*math.pi)
    h=(2*beta*math.cos(ang),0. if cl=='axial' else 2*beta*math.sin(ang))
    base=(rng.uniform(-2,65),rng.uniform(-2,65))
    # half of a round trip for transmit, full round trip for internal reflect
    base=pos(base,h,.5 if kind=='transmit' else 1)
    N=[truncation(t,q,eps) for t,q in zip(T,Q)]
    if any(n is None or n>4096 for n in N):stats['cap']+=1;continue
    tail=.5*sum(t*q**n for t,q,n in zip(T,Q,N));stats['max_tail']=max(stats['max_tail'],tail)
    a,c0=direct(tex,base,h,W,Q,N);g,c1=grouped(tex,base,h,W,Q,N)
    e=float(np.max(abs(a-g)));stats['maxerr']=max(stats['maxerr'],e);assert e<2e-10,(cl,j,e)
    a0=.5*sum(T)*sample(tex,base);muweighted=.5*sum(t*q/(1-q) for t,q in zip(T,Q));ctr=.5*sum(T);a1=ctr*sample(tex,pos(base,h,muweighted/ctr)) if ctr>0 else a0;se=float(np.max(abs(a-a0)));ce=float(np.max(abs(a-a1)));stats['single_error']+=se**2;stats['centroid_error']+=ce**2;stats['max_single']=max(stats['max_single'],se);stats['under8']+=min(c0,c1)<=8;stats['over8']+=min(c0,c1)>8;stats['cases']+=1;stats['shared_direct']+=c0;stats['hybrid']+=min(c0,c1);stats['group_win']+=c1<c0;stats['maxcost']=max(stats['maxcost'],c0)
    # independent infinite-bounds reference for small subset, stronger direct truncation
    if j%40==0:
     refN=[truncation(t,q,1e-10) for t,q in zip(T,Q)]
     ref,_=direct(tex,base,h,W,Q,refN)
     assert np.max(abs(g-ref))<=tail+1e-10
  stats['single_error']=math.sqrt(stats['single_error']/stats['cases']);stats['centroid_error']=math.sqrt(stats['centroid_error']/stats['cases']);print(cl,stats, 'fetch ratio',stats['hybrid']/max(1,stats['shared_direct']))
 # physical energy once for lossless slab: Rfront + all internal reflected + transmitted ==1
 for mu in [1,.5,.01,1e-5]:
  W,Q,T,mt,R=params(mu,1.5,0,'transmit');_,_,Tr,_,_=params(mu,1.5,0,'reflect')
  print('energy',mu,'T',T,'Rfront',R,'Rinternal',Tr,'sum',[t+r+u for t,r,u in zip(T,R,Tr)])
if __name__=='__main__':main()
