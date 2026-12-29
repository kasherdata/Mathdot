import math, random, struct, fractions, collections
import numpy as np
F=fractions.Fraction
np.seterr(all='ignore')
def sq(x): return x*x
def dot32(a,b): return np.float32(np.float32(np.float32(a[0]*b[0])+np.float32(a[1]*b[1]))+np.float32(a[2]*b[2]))
def legacy(q,a,b,cap):
 n=b-a;p=q-a; l=dot32(n,n)
 if l<np.float32(1e-20):return a.copy(),False,True
 v=dot32(n,p); t=np.float32(v/l)
 risk=not all(np.isfinite(x).all() for x in [n,p,l,v,t])
 out=a if cap and t<=0 else b if cap and t>=1 else a+n*t
 return out.copy(),risk or not np.isfinite(out).all(),False
def ex(q,a,b,cap,deg):
 a,b,q=([[F(float(x)) for x in v] for v in [a,b,q]])
 if deg:return a
 n=[y-x for x,y in zip(a,b)];p=[y-x for x,y in zip(a,q)];l=sum(x*x for x in n)
 if l==0:return a
 t=sum(x*y for x,y in zip(n,p))/l
 if cap:t=min(F(1),max(F(0),t))
 return [x+y*t for x,y in zip(a,n)]
def bounds(lo,hi):return math.nextafter(lo,-math.inf),math.nextafter(hi,math.inf)
def add(a,b):return bounds(a[0]+b[0],a[1]+b[1])
def neg(a):return -a[1],-a[0]
def sub(a,b):return add(a,neg(b))
def mul(a,b):
 v=[x*y for x in a for y in b];return bounds(min(v),max(v))
def div(a,b):
 if b[0]<=0:return (-math.inf,math.inf)
 v=[x/y for x in a for y in b];return bounds(min(v),max(v))
def i(x):return float(x),float(x)
def idot(a,b):
 z=(0.,0.)
 for x,y in zip(a,b):z=add(z,mul(x,y))
 return z
def cross(a,b):return [sub(mul(a[(k+1)%3],b[(k+2)%3]),mul(a[(k+2)%3],b[(k+1)%3])) for k in range(3)]
def f32moment(a,b):
 out=[]
 for k in range(3):
  x=float(a[(k+1)%3])*float(b[(k+2)%3]);y=float(a[(k+2)%3])*float(b[(k+1)%3]);out.append((0.,0.) if x==y else bounds(x-y,x-y))
 return out
def cert(q,a,b,cap):
 nonzero=np.flatnonzero(a!=b)
 if len(nonzero)==1:
  k=nonzero[0];r=a.copy();r[k]=np.clip(q[k],min(a[k],b[k]),max(a[k],b[k])) if cap else q[k]
  return r,'axis'
 aa,bb,qq=([i(x) for x in v] for v in [a,b,q])
 n=[sub(y,x) for x,y in zip(aa,bb)];p=[sub(y,x) for x,y in zip(aa,qq)]
 d=idot(n,n);t=div(idot(n,p),d)
 if cap and t[1]<=0:return a.copy(),'endpoint'
 if cap and t[0]>=1:return b.copy(),'endpoint'
 in_line=not cap or (t[0]>=0. and t[1]<=1.)
 if cap:t=(max(t[0],0.),min(t[1],1.))
 r=[add(x,mul(y,t)) for x,y in zip(aa,n)]
 # centered projection: q + n*t-p. mathematically equal, generally a different cancellation ordering.
 r2=[add(x,sub(mul(y,t),z)) for x,y,z in zip(qq,n,p)]
 r=[(max(x[0],y[0]),min(x[1],y[1])) for x,y in zip(r,r2)]
 if in_line:
  # n x (a x b) is the line offset scaled by |n|^2. F32 original products are exact in binary64.
  offset=cross(n,f32moment(a,b));dq=idot(n,qq)
  r3=[div(add(mul(ni,dq),o),d) for ni,o in zip(n,offset)]
  r=[(max(x[0],y[0]),min(x[1],y[1])) for x,y in zip(r,r3)]
 out=[]
 for lo,hi in r:
  if not(math.isfinite(lo) and math.isfinite(hi) and lo<=hi):return None,'uncertain'
  l,h=np.float32(lo),np.float32(hi)
  if not np.isfinite(l) or l!=h:return None,'uncertain'
  out.append(l)
 return np.array(out,dtype=np.float32),'interval'
def wide(q,a,b,cap):
 q,a,b=(x.astype(np.float64) for x in [q,a,b]);n=b-a;p=q-a;t=np.dot(n,p)/np.dot(n,n)
 if cap:t=np.clip(t,0.,1.)
 return (a+n*t).astype(np.float32)
def centered(q,a,b,cap):
 q,a,b=(x.astype(np.float64) for x in [q,a,b]);n=b-a;p=q-a;d=np.dot(n,n);t=np.dot(n,p)/d
 if cap and t<=0:return a.astype(np.float32)
 if cap and t>=1:return b.astype(np.float32)
 return ((n*np.dot(n,q)+np.cross(n,np.cross(a,b)))/d).astype(np.float32)
def rnd(x):
 # exact nearest binary32 using nearest double only to locate neighbor candidates.
 try:y=np.float32(float(x))
 except OverflowError:return np.float32(math.copysign(math.inf,float(x>0) or -1))
 if not np.isfinite(y):return y
 v=[y,np.nextafter(y,np.float32(-math.inf)),np.nextafter(y,np.float32(math.inf))]
 v=[z for z in v if np.isfinite(z)]
 return min(v,key=lambda z:(abs(F(float(z))-x),int(z.view(np.uint32))&1))
def bits(x):return x.view(np.uint32)
def same(a,b):return np.array_equal(a,b,equal_nan=True)
rng=np.random.default_rng(49190)
stats=collections.Counter()
for group,number in [('ordinary',10000),('large',6000),('mixed',6000),('axis',3000),('opposing',1000)]:
 for k in range(number):
  def draw(e):return (rng.uniform(-1,1,3)*10.**e).astype(np.float32)
  if group=='ordinary':
   a,b,q=(draw(rng.uniform(-3,5)) for _ in range(3))
  elif group=='large':
   e=rng.uniform(18.5,38);a,b,q=(draw(e) for _ in range(3))
  elif group=='mixed':
   a,b,q=(draw(rng.uniform(-10,38)) for _ in range(3))
  elif group=='axis':
   a=draw(rng.uniform(-6,30));b=a.copy();i0=rng.integers(3);b[i0]=draw(rng.uniform(-9,38))[i0];q=draw(rng.uniform(-9,38))
  else:
   a=draw(rng.uniform(22,38));b=-a;q=draw(rng.uniform(-3,8))
  for cap in [True,False]:
   old,risk,deg=legacy(q,a,b,cap)
   stat=lambda key:stats.update([(group,cap,key)])
   stat('total')
   if not risk or deg:
    stat('unchanged_bytewise');continue
   stat('risk')
   ref=np.array([rnd(x) for x in ex(q,a,b,cap,deg)],dtype=np.float32)
   if not np.isfinite(ref).all():
    stat('unrepresentable');continue
   if same(old,ref):stat('old_exact')
   if same(wide(q,a,b,cap),ref):stat('f64_exact')
   else:stat('f64_wrong')
   if same(centered(q,a,b,cap),ref):stat('f64_center_exact')
   out,kind=cert(q,a,b,cap)
   stat(kind)
   if out is not None:
    if same(out,ref):stat('cert_exact')
    else:stat('CERT_WRONG')
for key,value in sorted(stats.items()):print(*key,value)
assert not any(k[-1]=='CERT_WRONG' for k in stats)
